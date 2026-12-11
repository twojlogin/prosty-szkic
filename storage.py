import json
import os
import time
from pathlib import Path
from typing import Any

import config


def _default_data() -> dict:
    return {"seen": {}, "tells": {}}


def load_data() -> dict:
    path = Path(config.DATA_FILE)
    if not path.exists():
        return _default_data()
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return _default_data()
        data.setdefault("seen", {})
        data.setdefault("tells", {})
        return data
    except Exception:
        return _default_data()


def save_data(data: dict) -> None:
    path = Path(config.DATA_FILE)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def record_seen(nick: str, channel: str, text: str) -> None:
    if not nick:
        return
    data = load_data()
    data["seen"][nick.lower()] = {
        "nick": nick,
        "channel": channel,
        "text": (text or "")[:300],
        "ts": int(time.time()),
    }
    save_data(data)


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
    save_data(data)


def pop_tells(nick: str) -> list[dict[str, Any]]:
    data = load_data()
    key = (nick or "").lower()
    tells = data.get("tells", {}).pop(key, [])
    if tells:
        save_data(data)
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
