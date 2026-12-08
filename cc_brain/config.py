import json
import os
from pathlib import Path
from .paths import DATA, WIKI

_ENV_FILE = DATA / ".env"
if _ENV_FILE.exists():
    for line in _ENV_FILE.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ[k.strip()] = v.strip()

CONFIG_PATH = DATA / "config.json"

DEFAULTS = {
    "extraction_mode": "smart",
    "debounce_seconds": 3,
    "sources": ["pi", "hermes", "dsh"],  # session dirs the daemon watches (dsh = $DSH_HOME/sessions)
    "summary_dir": str(DATA / "summaries"),
    "error_log": str(DATA / "logs" / "errors.log"),
    "wiki_dir": str(WIKI),
    "queue_dir": str(DATA / "queue"),
    "state_dir": str(DATA / "state"),
    "search_db": str(DATA / "search.db"),
    "brain_db": str(DATA / "brain.db"),
    "embedding": {"enabled": True, "url": "http://localhost:11434", "model": "nomic-embed-text"},
    "pid_file": str(DATA / "cc-brain.pid"),
    "consolidation_min_interval_s": 900,
    "skills_min_interval_s": 1800,
    "failures_min_interval_s": 1800,
    "identity_min_interval_s": 3600,
    "llm": {"chain": []},  # pi models, e.g. ["opencode-go/deepseek-v4.1-flash"]; see llm.py
}


def _deep_merge(base, override):
    result = dict(base)
    for k, v in override.items():
        if k in result and isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = v
    return result


def load_config(path=None):
    path = Path(path) if path else CONFIG_PATH
    config = dict(DEFAULTS)

    if path.exists():
        with open(path) as f:
            user_config = json.load(f)
        config = _deep_merge(config, user_config)

    for d in ("summary_dir", "error_log", "wiki_dir", "queue_dir", "state_dir", "search_db", "brain_db", "pid_file"):
        config[d] = str(Path(config[d]).expanduser())

    Path(config["summary_dir"]).mkdir(parents=True, exist_ok=True)
    Path(config["error_log"]).parent.mkdir(parents=True, exist_ok=True)
    Path(config["queue_dir"]).mkdir(parents=True, exist_ok=True)
    Path(config["state_dir"]).mkdir(parents=True, exist_ok=True)

    return config

