"""LLM calls for cc-brain's background work (summaries, memory ops, sleep), all through pi.

pi (github.com/earendil-works/pi) is the only backend: it owns providers, logins and API keys, so any model
pi can reach works here (OpenCode Go, Anthropic, OpenAI, Google, OpenRouter, Ollama, custom models.json...).
`cc-brain init` installs a pinned pi into ~/.cc-brain/pi; logins are shared with ~/.pi/agent (`cc-brain pi`
opens the bundled pi so you can `/login`).

config["llm"]["chain"] is an ordered list of models; the first that answers wins:
  "chain": ["opencode-go/deepseek-v4.1-flash", {"model": "meridian/claude-sonnet-5", "thinking": "off"}]
Entry fields: model ("provider/id", required), thinking (off|minimal|low|medium|high, default "low"),
timeout (s). llm.<task>.thinking overrides the default per task. llm.pi = {"bin", "node"} overrides the pi
binary (set by init).

Contract: returns the text, or None. Truncated output is never returned; meta["truncated"] = True tells the
caller to retry shorter. Every attempt (with pi's token and $ cost) goes to ~/.cc-brain/logs/llm.jsonl.
"""

import json
import logging
import re
import shutil
import subprocess
import tempfile
import time

from .paths import DATA

logger = logging.getLogger("cc-brain")

LOG = DATA / "logs" / "llm.jsonl"
PI_HOME = DATA / "pi"                         # bundled pi (cc-brain init)
PI_CLI = PI_HOME / "node_modules" / "@earendil-works" / "pi-coding-agent" / "dist" / "bundle" / "cli.js"
COOLDOWN_S = 900          # skip a model this long after a hard failure (no credit, auth, rate limit)
MAX_CALL_S = 180          # wall-clock cap per attempt (llm.max_call_seconds overrides)
MIN_GAP_S = 5             # min wall-clock gap between call starts (llm.min_interval_s) — keeps replays slow
HARD = re.compile(r"\b(401|402|403|429)\b|expired|unauthori[sz]ed|forbidden|no api key|api key|credit|quota|"
                  r"rate.?limit|exhausted|login|insufficient", re.I)
# a bare pi run: no tools, extensions, skills, templates, context files, MCP, saved session, update check
PI_FLAGS = ["-p", "--mode", "json", "--offline", "--no-tools", "--no-extensions", "--no-skills",
            "--no-prompt-templates", "--no-context-files", "--no-mcp", "--no-session", "--no-themes"]
_cooldown = {}
_last_call = 0.0


class HardFail(Exception):
    """Model unusable for a while (auth, credit, rate limit, pi missing)."""


def _log(entry):
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a") as f:
            f.write(json.dumps(entry) + "\n")
    except OSError:
        pass


def _strip_fence(text):
    m = re.fullmatch(r"\s*```[a-zA-Z]*\n(.*?)\n```\s*", text or "", flags=re.S)
    return m.group(1) if m else text


def entries(config):
    """Normalised chain: [{"name", "model", ...}]. Strings are shorthand for {"model": s}."""
    out = []
    for p in (config.get("llm") or {}).get("chain") or []:
        p = {"model": p} if isinstance(p, str) else dict(p)
        if p.get("type") not in (None, "pi") or "/" not in p.get("model", ""):
            logger.warning("llm.chain: skipping %s (only pi models 'provider/id' are supported)", p)
            continue
        p.setdefault("name", p["model"])
        out.append(p)
    return out


def pi_command(config):
    """argv prefix that runs pi: the bundled copy first, then llm.pi.bin, then pi on PATH."""
    pi_cfg = (config.get("llm") or {}).get("pi") or {}
    node = pi_cfg.get("node") or shutil.which("node")
    bin_ = pi_cfg.get("bin")
    if not bin_ and PI_CLI.exists():
        bin_ = str(PI_CLI)
    if bin_ and bin_.endswith(".js"):
        if not node:
            raise HardFail("node not found (pi needs Node >= 22)")
        return [node, bin_]
    bin_ = bin_ or shutil.which("pi")
    if not bin_:
        raise HardFail("pi not found (run `cc-brain init`)")
    return [bin_]


def _parse_events(stdout):
    """Last assistant message from pi's --mode json event stream."""
    msg = None
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") in ("turn_end", "message_end") and (ev.get("message") or {}).get("role") == "assistant":
            msg = ev["message"]
        elif ev.get("type") == "agent_end":
            msg = next((m for m in reversed(ev.get("messages") or []) if m.get("role") == "assistant"), msg)
    return msg


def _pi(p, task_cfg, messages, json_mode, meta, config):
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    user = "\n\n".join(m["content"] for m in messages if m["role"] != "system")
    # always passed: an explicit --append-system-prompt stops pi from appending the user's APPEND_SYSTEM.md
    append = ("Reply with a single JSON object only, no prose, no code fences." if json_mode
              else "Reply with the requested output only.")
    provider, model = p["model"].split("/", 1)
    # --provider + --model: an exact id, never pi's fuzzy match (which can silently pick another provider)
    cmd = [*pi_command(config), *PI_FLAGS, "--provider", provider, "--model", model,
           "--thinking", p.get("thinking") or task_cfg.get("thinking") or "low",
           "--system-prompt", system, "--append-system-prompt", append]
    # Deadline on the wall clock (time.time), not the monotonic clock subprocess.run uses: macOS
    # pauses the monotonic clock during sleep, which let one call run 87 min across a lid-close.
    deadline = time.time() + meta["cap"]
    with tempfile.TemporaryDirectory(prefix="cc-brain-pi-") as cwd, tempfile.TemporaryFile("w+") as fin, \
            tempfile.TemporaryFile("w+") as fout, tempfile.TemporaryFile("w+") as ferr:
        fin.write(user)
        fin.seek(0)
        try:
            proc = subprocess.Popen(cmd, stdin=fin, stdout=fout, stderr=ferr, text=True, cwd=cwd)
        except OSError as e:
            raise HardFail(f"pi not runnable: {e}")
        while proc.poll() is None:
            if time.time() > deadline:
                proc.kill()
                proc.wait()
                raise TimeoutError(f"pi exceeded {meta['cap']}s wall clock")
            time.sleep(0.5)
        fout.seek(0)
        ferr.seek(0)
        stdout, stderr = fout.read(), ferr.read()
    msg = _parse_events(stdout)
    if not msg:
        err = (stderr or stdout)[-300:].strip()
        raise (HardFail if HARD.search(err) else RuntimeError)(f"pi rc={proc.returncode}: {err}")
    usage = msg.get("usage") or {}
    meta["usage"] = {"prompt_tokens": usage.get("input"), "completion_tokens": usage.get("output"),
                     "cost_usd": (usage.get("cost") or {}).get("total")}
    stop = msg.get("stopReason")
    if stop == "error":
        err = (msg.get("errorMessage") or "unknown error")[:300]
        raise (HardFail if HARD.search(err) else RuntimeError)(f"pi: {err}")
    if stop == "length":
        meta["truncated"] = True
        return None
    text = "".join(c.get("text", "") for c in msg.get("content") or [] if c.get("type") == "text").strip()
    return _strip_fence(text) or None


def call_api(config, messages, task="default", json_mode=False, meta=None):
    meta = {} if meta is None else meta
    global _last_call
    llm_cfg = config.get("llm") or {}
    task_cfg = llm_cfg.get(task) or {}
    chain = entries(config)
    if not chain:
        logger.error("LLM: llm.chain is empty (task=%s); run `cc-brain init`", task)
        return None
    now = time.time()
    for p in chain:
        name = p["name"]
        if _cooldown.get(name, 0) > now:
            continue
        wait = _last_call + llm_cfg.get("min_interval_s", MIN_GAP_S) - time.time()
        if wait > 0:
            time.sleep(wait)
        _last_call = time.time()
        cap = min(p.get("timeout", MAX_CALL_S), llm_cfg.get("max_call_seconds", MAX_CALL_S))
        attempt: dict = {"cap": cap}
        t0 = time.time()
        status = "ok"
        try:
            text = _pi(p, task_cfg, messages, json_mode, attempt, config)
            if text is None:
                status = "truncated" if attempt.get("truncated") else "empty"
        except HardFail as e:
            _cooldown[name] = time.time() + COOLDOWN_S
            status, text = f"hardfail: {e}"[:300], None
        except Exception as e:  # timeouts, 5xx, bad output: try the next model, no cooldown
            status, text = f"error: {e}"[:300], None
        _log({"ts": round(t0), "task": task, "provider": name, "model": p["model"], "status": status,
              "secs": round(time.time() - t0, 1),
              **{k: v for k, v in attempt.get("usage", {}).items() if v is not None}})
        if text:
            meta["provider"] = name
            return text
        if status != "ok":
            logger.warning("LLM %s failed (task=%s): %s", name, task, status)
        if status == "truncated":
            meta["truncated"] = True  # let the caller retry shorter rather than burn the whole chain
            return None
    logger.error("LLM chain exhausted (task=%s)", task)
    return None
