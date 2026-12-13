import json
import os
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


def _load_presets() -> dict:
    presets = {
        "pirc": {"host": "irc.pirc.pl", "port": 6667, "ssl": False},
        "local": {"host": "127.0.0.1", "port": 6667, "ssl": False},
    }
    path = BASE_DIR / "servers.json"
    if not path.exists():
        return presets
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for k, v in data.items():
                if isinstance(k, str) and isinstance(v, dict):
                    presets[k] = v
    except Exception:
        pass
    return presets


SERVER_PRESET = os.getenv("SERVER_PRESET", "pirc").strip()
PRESETS = _load_presets()
_preset = PRESETS.get(SERVER_PRESET, {})


# Ręczne IRC_* nadpisuje preset
IRC_SERVER = os.getenv("IRC_SERVER", "").strip() or _preset.get("host", "irc.pirc.pl")
IRC_PORT = int(os.getenv("IRC_PORT", str(_preset.get("port", 6667))))
IRC_SSL = _env_bool("IRC_SSL", bool(_preset.get("ssl", False)))
IRC_NICK = os.getenv("IRC_NICK", "szkic-jebany").strip() or "szkic-jebany"
IRC_REALNAME = os.getenv("IRC_REALNAME", "szkic-jebany").strip() or "szkic-jebany"
_channels_raw = os.getenv("IRC_CHANNELS")
if _channels_raw is None:
    IRC_CHANNELS = [c.strip() for c in _preset.get("channels", []) if c.strip()]
else:
    IRC_CHANNELS = [c.strip() for c in _channels_raw.split(",") if c.strip()]
IRC_PASSWORD = os.getenv("IRC_PASSWORD", "").strip()

CMD_PREFIX = os.getenv("CMD_PREFIX", "!").strip() or "!"

# Antyflood / limity
MAX_REPLY_LINES = max(1, min(int(os.getenv("MAX_REPLY_LINES", "2")), 5))
MAX_REPLY_CHARS = max(100, min(int(os.getenv("MAX_REPLY_CHARS", "420")), 800))
CMD_COOLDOWN_SEC = max(0, int(os.getenv("CMD_COOLDOWN_SEC", "5")))
CMD_GLOBAL_MAX_PER_30S = max(0, int(os.getenv("CMD_GLOBAL_MAX_PER_30S", "20")))

# Admin
OWNER_NICKS = [n.strip().lower() for n in os.getenv("OWNER_NICKS", "").split(",") if n.strip()]

# Plik danych (seen/tell)
DATA_FILE = os.getenv("DATA_FILE", "").strip() or str(BASE_DIR / "data.json")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
