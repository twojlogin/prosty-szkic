import os
import json
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

BASE_DIR = Path(__file__).resolve().parent


def _env_bool(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on", "tak")


def load_server_presets() -> dict:
    path = BASE_DIR / "servers.json"
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("servers", {})
    except Exception:
        return {}


SERVER_PRESETS = load_server_presets()
SERVER_PRESET = os.getenv("SERVER_PRESET", "pirc").strip()
_preset = SERVER_PRESETS.get(SERVER_PRESET, {})

# Ręczne IRC_* nadpisuje preset
IRC_SERVER = os.getenv("IRC_SERVER", "").strip() or _preset.get("host", "irc.pirc.pl")
IRC_PORT = int(os.getenv("IRC_PORT", str(_preset.get("port", 6667))))
IRC_SSL = _env_bool("IRC_SSL", bool(_preset.get("ssl", False)))
IRC_NICK = os.getenv("IRC_NICK", "irc-szkic").strip() or "irc-szkic"
IRC_REALNAME = os.getenv("IRC_REALNAME", "irc-szkic").strip() or "irc-szkic"
_channels_raw = os.getenv("IRC_CHANNELS")
if _channels_raw is None:
    IRC_CHANNELS = [c.strip() for c in _preset.get("channels", []) if c.strip()]
else:
    IRC_CHANNELS = [c.strip() for c in _channels_raw.split(",") if c.strip()]
IRC_PASSWORD = os.getenv("IRC_PASSWORD", "").strip()
NICKSERV_PASSWORD = os.getenv("NICKSERV_PASSWORD", "").strip()

CMD_PREFIX = os.getenv("CMD_PREFIX", "!").strip() or "!"

# Antyflood / limity
MAX_REPLY_LINES = max(1, min(int(os.getenv("MAX_REPLY_LINES", "2")), 5))
MAX_REPLY_CHARS = max(100, min(int(os.getenv("MAX_REPLY_CHARS", "420")), 800))

# Admin
OWNER_NICKS = [n.strip().lower() for n in os.getenv("OWNER_NICKS", "").split(",") if n.strip()]

# Plik danych (seen/tell)
DATA_FILE = os.getenv("DATA_FILE", str(BASE_DIR / "data.json"))

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
