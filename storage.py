import json
import os
import time
from pathlib import Path
from typing import Any

import config

_cache: dict | None = None
_dirty = 0


def _default_data() -> dict:
    return {"seen": {}, "tells": {}}


def load_data() -> dict:
    global _cache
    if _cache is not None:
        return _cache
    path = Path(config.DATA_FILE)
    if not path.exists():
        _cache = _default_data()
        return _cache
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            _cache = _default_data()
            return _cache
        data.setdefault("seen", {})
        data.setdefault("tells", {})
        _cache = data
        return _cache
    except Exception:
        _cache = _default_data()
        return _cache


def save_data(data: dict, force: bool = True) -> None:
    global _cache, _dirty
    _cache = data
    if not force:
        _dirty += 1
        if _dirty < 20:
            return
    _dirty = 0
    path = Path(config.DATA_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def record_seen(nick: str, channel: str, text: str) -> None:
    if not nick:
        return
    data = load_data()
    seen = data.setdefault("seen", {})
    seen[(nick or "").lower()] = {
        "nick": nick,
        "channel": channel,
        "text": (text or "")[:300],
        "ts": int(time.time()),
    }
    # limit rozmiaru
    if len(seen) > 2000:
        for k in list(seen.keys())[: len(seen) - 2000]:
            seen.pop(k, None)
    save_data(data, force=False)


def get_seen(nick: str) -> dict | None:
    data = load_data()
    return data.get("seen", {}).get((nick or "").lower())


def add_tell(target_nick: str, from_nick: str, msg: str, channel: str) -> None:
    data = load_data()
    tells = data.setdefault("tells", {})
    key = (target_nick or "").lower()
    bucket = tells.setdefault(key, [])
    bucket.append({
        "from": from_nick,
        "msg": (msg or "")[:300],
        "ts": int(time.time()),
        "channel": channel,
    })
    # limit pamięci
    if len(bucket) > 20:
        tells[key] = bucket[-20:]
    save_data(data, force=True)


def pop_tells(nick: str) -> list[dict[str, Any]]:
    data = load_data()
    key = (nick or "").lower()
    tells = data.get("tells", {}).pop(key, [])
    if tells:
        save_data(data, force=True)
    return tells


def fmt_ago(ts: int) -> str:
    sec = max(0, int(time.time()) - int(ts or 0))
    if sec < 60:
        return f"{sec}s temu"
    m, s = divmod(sec, 60)
    if m < 60:
        return f"{m}m temu"
    h, m = divmod(m, 60)
    if h < 24:
        return f"{h}h {m}m temu"
    d, h = divmod(h, 24)
    return f"{d}d {h}h temu"
