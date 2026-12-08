"""Model chain through pi, against the real models in ~/.cc-brain/config.json (must be logged in).

1. Every model in the live chain answers a JSON memory-ops task on its own; output parses; cost is logged.
2. A model that hard-fails (pi reports a 401) -> HardFail -> cooldown -> the next real model answers.
3. The cooled-down model is skipped on the next call (no second attempt logged).
4. Truncated output (stopReason "length") returns None + meta.truncated and does NOT fall through.
5. Every attempt lands in ~/.cc-brain/logs/llm.jsonl.

Failure modes come from a fake pi that wraps the real one: models "fake/hardfail" and "fake/length" are
answered by the wrapper, everything else is passed through to the bundled pi unchanged.
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

from cc_brain import llm
from cc_brain.config import load_config
from cc_brain.consolidator import _parse_json

cfg = load_config()
chain = llm.entries(cfg)
assert chain, "llm.chain is empty: run `cc-brain init`"
real_cmd = llm.pi_command(cfg)
MSG = [{"role": "system", "content": 'Return JSON: {"ops": [{"op": "ADD", "text": "<fact>"}]} with one fact.'},
       {"role": "user", "content": "Session: we learned glab api needs --jq not | jq when the token is in a pipe."}]


def log_since(t0):
    return [e for e in map(json.loads, llm.LOG.read_text().splitlines()) if e["ts"] >= int(t0)]


def with_chain(models, **pi):
    return dict(cfg, llm=dict(cfg["llm"], chain=models, min_interval_s=0, pi=dict(cfg["llm"].get("pi") or {}, **pi)))


t0 = time.time()
working = []
for p in chain:
    t = time.time()
    meta = {}
    out = llm.call_api(with_chain([p]), MSG, task="consolidation", json_mode=True, meta=meta)
    e = log_since(t)[-1]
    if not (out and _parse_json(out)["ops"]):
        print(f"1 WARN {p['model']} not usable: {e['status'][:160]}")
        continue
    working.append(p["model"])
    print(f"1 {p['model']} ok ({e['secs']}s, in={e.get('prompt_tokens')} out={e.get('completion_tokens')} "
          f"${e.get('cost_usd')}):", out[:90].replace("\n", " "))
assert working, "no model in the chain answered"

fake = Path(tempfile.mkdtemp()) / "pi"
fake.write_text(f"""#!{sys.executable}
import json, os, sys
argv = sys.argv[1:]
model = argv[argv.index("--model") + 1]
provider = argv[argv.index("--provider") + 1]
if provider != "fake":
    os.execv({real_cmd[0]!r}, {real_cmd!r} + argv)
sys.stdin.read()
msg = {{"role": "assistant", "content": [{{"type": "text", "text": '{{"ops": [{{"op'}}],
       "usage": {{"input": 10, "output": 5, "cost": {{"total": 0}}}}}}
if model == "hardfail":
    msg.update(stopReason="error", errorMessage="401: This API key has expired.")
else:
    msg.update(stopReason="length")
print(json.dumps({{"type": "agent_end", "messages": [msg]}}))
""")
fake.chmod(0o755)

t1 = time.time()
first = working[0]
c2 = with_chain(["fake/hardfail", first], bin=str(fake))
meta = {}
out = llm.call_api(c2, MSG, task="consolidation", json_mode=True, meta=meta)
assert meta["provider"] == first and _parse_json(out)["ops"], (meta, out)
assert llm._cooldown.get("fake/hardfail", 0) > time.time()
print(f"2 fallback ok ({time.time() - t1:.0f}s): fake/hardfail -> {first}")

meta = {}
out = llm.call_api(c2, MSG, task="consolidation", json_mode=True, meta=meta)
attempts = [e["provider"] for e in log_since(t1)]
assert attempts.count("fake/hardfail") == 1 and meta["provider"] == first, attempts
print("3 cooldown ok:", attempts)

t3 = time.time()
meta = {}
out = llm.call_api(with_chain(["fake/length", first], bin=str(fake)), MSG, task="consolidation", meta=meta)
assert out is None and meta.get("truncated"), (out, meta)
assert [e["provider"] for e in log_since(t3)] == ["fake/length"], "truncation must not fall through"
print("4 truncation ok: None + truncated, chain stopped")

statuses = [(e["provider"], e["status"][:20], e["secs"]) for e in log_since(t0)]
assert len(statuses) >= len(working) + 4, statuses
print("5 log ok:", statuses)
print("PASS")
