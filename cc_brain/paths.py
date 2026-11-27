"""Profile-aware base paths.

One profile = one data dir. `CC_BRAIN_HOME` selects it (default ~/.cc-brain), so a second profile
(e.g. personal vs work) is just another dir + its own daemon/MCP entry with that env var set.
`DSH_HOME` (DeepSeek Harness's own override) selects which dsh sessions dir the daemon watches.
"""
import os
from pathlib import Path

DEFAULT_HOME = Path.home() / ".cc-brain"
DATA = Path(os.environ["CC_BRAIN_HOME"]).expanduser() if os.environ.get("CC_BRAIN_HOME") else DEFAULT_HOME
IS_DEFAULT = DATA == DEFAULT_HOME
# ~/.cc-brain-personal -> "personal"; used for the service label and log lines
PROFILE = "default" if IS_DEFAULT else DATA.name.removeprefix(".cc-brain-").lstrip(".") or "custom"

# the default profile keeps its historical wiki location; extra profiles keep theirs inside the data dir
WIKI = Path.home() / "llm-wiki" if IS_DEFAULT else DATA / "wiki"

DSH_HOME = Path(os.environ["DSH_HOME"]).expanduser() if os.environ.get("DSH_HOME") else Path.home() / ".dsh"
