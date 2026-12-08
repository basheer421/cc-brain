"""Summarizer never overwrites a good summary with truncated output; one shorter retry, then gives up.
pi is replaced by a fake that replays stopReason "length" a set number of times."""

import json
import sys
import tempfile
from pathlib import Path

from cc_brain import daemon
from cc_brain.pi_sessions import PiSessionTracker, _header, _summary_path

tmp = Path(tempfile.mkdtemp())
seq, calls = tmp / "seq", tmp / "calls.jsonl"
fake = tmp / "pi"
fake.write_text(f"""#!{sys.executable}
import json, sys
argv = sys.argv[1:]
system = argv[argv.index("--system-prompt") + 1]
sys.stdin.read()
left = int(open({str(seq)!r}).read() or 0)
open({str(seq)!r}, "w").write(str(max(left - 1, 0)))
open({str(calls)!r}, "a").write(json.dumps(system[-120:]) + "\\n")
cut = left > 0
msg = {{"role": "assistant", "stopReason": "length" if cut else "stop", "usage": {{}},
       "content": [{{"type": "text", "text": "# PARTIAL CUT" if cut else "# new summary\\n## Goal\\nok"}}]}}
print(json.dumps({{"type": "agent_end", "messages": [msg]}}))
""")
fake.chmod(0o755)


def n_calls():
    return [json.loads(l) for l in calls.read_text().splitlines()] if calls.exists() else []


cfg = {"summary_dir": str(tmp), "state_dir": str(tmp),
       "llm": {"chain": ["fake/model"], "min_interval_s": 0, "pi": {"bin": str(fake)}}}
sess = tmp / "s.jsonl"
sess.write_text(json.dumps({"type": "session", "cwd": str(Path.home() / "code" / "example-app"), "id": "abc", "timestamp": "2026-10-01T10:00:00Z"}) + "\n"
                + json.dumps({"type": "message", "timestamp": "2026-10-01T10:01:00Z", "message": {"role": "user", "content": "hello work"}}) + "\n")
t = PiSessionTracker(cfg, daemon._call_api, lambda *a, **k: None)
sp = _summary_path(cfg, _header(sess), sess)
sp.write_text("# GOOD OLD SUMMARY\n")

seq.write_text("2")
t._summarize(str(sess))
c = n_calls()
print("case1 both truncated: calls=%d, file=%r, offset_saved=%s" % (len(c), sp.read_text().strip(), str(sess) in t._offsets))
assert sp.read_text() == "# GOOD OLD SUMMARY\n" and len(c) == 2 and "Compress harder" in c[1]

calls.unlink()
seq.write_text("1")
t._summarize(str(sess))
c = n_calls()
print("case2 retry succeeds: calls=%d, file=%r" % (len(c), sp.read_text().strip()[:20]))
assert sp.read_text().startswith("# new summary") and len(c) == 2
print("PASS")
