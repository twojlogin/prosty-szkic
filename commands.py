import time
from collections import deque

import config
from plugins.wiki import cmd_wiki
from storage import record_seen, get_seen, add_tell, pop_tells, fmt_ago

_last_cmd_ts: dict[str, float] = {}
_global_cmd_ts: deque[float] = deque()
_started_at = time.time()


def _limit_lines(lines: list[str]) -> list[str]:
    out = []
    for line in lines:
        line = " ".join((line or "").split())
        if not line:
            continue
        if len(line) > config.MAX_REPLY_CHARS:
            line = line[: config.MAX_REPLY_CHARS - 3].rstrip() + "..."
        out.append(line)
        if len(out) >= config.MAX_REPLY_LINES:
            break
    return out


def _cooldown_blocked(nick: str) -> bool:
    cooldown = getattr(config, "CMD_COOLDOWN_SEC", 0) or 0
    if cooldown <= 0:
        return False
    key = (nick or "").lower()
    now = time.time()
    last = _last_cmd_ts.get(key, 0.0)
    if now - last < cooldown:
        return True
    _last_cmd_ts[key] = now
    if len(_last_cmd_ts) > 500:
        cutoff = now - cooldown * 2
        stale = [k for k, v in _last_cmd_ts.items() if v < cutoff]
        for k in stale:
            _last_cmd_ts.pop(k, None)
    return False


def _global_limit_blocked() -> bool:
    limit = getattr(config, "CMD_GLOBAL_MAX_PER_30S", 0) or 0
    if limit <= 0:
        return False
    now = time.time()
    window_start = now - 30
    while _global_cmd_ts and _global_cmd_ts[0] < window_start:
        _global_cmd_ts.popleft()
    if len(_global_cmd_ts) >= limit:
        return True
    _global_cmd_ts.append(now)
    return False


def is_owner(nick: str) -> bool:
    owners = getattr(config, "OWNER_NICKS", []) or []
    return (nick or "").lower() in owners


def handle_message(prefix: str, message: str, nick: str, channel: str, joined_channels: list[str] | None = None) -> dict:
    """
    Zwraca:
      {"replies": [...], "actions": [{"type":"join","channel":"#x"}, ...]}
    """
    replies: list[str] = []
    actions: list[dict] = []

    try:
        record_seen(nick, channel, message)
    except Exception:
        pass

    # zaległe !tell
    try:
        tells = pop_tells(nick)
        for t in tells[:2]:
            ago = fmt_ago(t.get("ts", 0))
            replies.append(f"{nick}: {t.get('from')} zostawił wiadomość ({ago}): {t.get('msg')}")
        if len(tells) > 2:
            replies.append(f"{nick}: masz jeszcze {len(tells) - 2} wiadomości w kolejce (napisz coś jeszcze).")
    except Exception:
        pass

    if not message.startswith(prefix):
        return {"replies": _limit_lines(replies), "actions": actions}

    raw = message[len(prefix):].strip()
    if not raw:
        return {"replies": _limit_lines(replies), "actions": actions}


    parts = raw.split(None, 1)
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""
    if len(arg) > 400:
        arg = arg[:400]

    known = {"help","pomoc","komendy","about","time","uptime","status","policja","1312","wiki","wikipedia","ask","asystent","seen","tell","say","join","part","quit","reconnect","stop"}
    if cmd not in known:
        return {"replies": [], "actions": []}

    # prosty antyspam: cooldown na użytkownika (owner pomijany)
    if not is_owner(nick) and _cooldown_blocked(nick):
        return {"replies": [], "actions": []}

    # globalny limit komend (ochrona przed floodem)
    if not is_owner(nick) and _global_limit_blocked():
        return {"replies": [], "actions": []}

    if cmd in ("help", "pomoc", "komendy"):
        replies.append("Komendy: !help !about !time !uptime !wiki <hasło> !ask <pytanie> !seen <nick> !tell <nick> <msg> !policja")
        if is_owner(nick):
            replies.append("Admin: !status !say <tekst> !join #kanal !part [#kanal] !quit(restart) !stop")
        return {"replies": _limit_lines(replies), "actions": actions, "reply_to": nick}


    if cmd == "about":
        chans = ", ".join(getattr(config, "IRC_CHANNELS", []) or []) or "(brak)"
        replies.append(f"szkic-jebany (Python/IRC) | nick: {getattr(config,'IRC_NICK','?')} | serwer: {getattr(config,'IRC_SERVER','?')}:{getattr(config,'IRC_PORT','?')} | kanały: {chans} | prefix: {getattr(config,'CMD_PREFIX','!')} | !help")
        return {"replies": _limit_lines(replies), "actions": actions}

    if cmd == "time":
        replies.append(time.strftime("%Y-%m-%d %H:%M:%S %Z").strip())
        return {"replies": _limit_lines(replies), "actions": actions}

    if cmd == "uptime":
        sec = int(time.time() - _started_at)
        h, rem = divmod(sec, 3600)
        m, s_ = divmod(rem, 60)
        replies.append(f"uptime: {h}h {m}m {s_}s")
        return {"replies": _limit_lines(replies), "actions": actions}

    if cmd == "status":
        if not is_owner(nick):
            replies.append("Brak uprawnień (OWNER_NICKS).")
            return {"replies": _limit_lines(replies), "actions": actions}
        sec = int(time.time() - _started_at)
        h, rem = divmod(sec, 3600)
        m, s_ = divmod(rem, 60)
        chans_cfg = ", ".join(getattr(config, "IRC_CHANNELS", []) or []) or "(brak)"
        chans_now = ", ".join(joined_channels or []) or "(brak)"
        replies.append(f"nick: {getattr(config,'IRC_NICK','?')} | serwer: {getattr(config,'IRC_SERVER','?')}:{getattr(config,'IRC_PORT','?')} | kanały(cfg): {chans_cfg} | kanały(now): {chans_now} | uptime: {h}h {m}m {s_}s")
        return {"replies": _limit_lines(replies), "actions": actions, "reply_to": nick}

    if cmd in ("policja", "1312"):
        replies.append("chuj w dupe policji")
        return {"replies": _limit_lines(replies), "actions": actions}

    if cmd in ("wiki", "wikipedia"):
        if not arg:
            replies.append("Użycie: !wiki <hasło>")
            return {"replies": _limit_lines(replies), "actions": actions}
        reply_to = channel if (channel or "").startswith("#") else nick
        actions.append({"type": "wiki", "target": reply_to, "term": arg})
        return {"replies": [], "actions": actions}

    if cmd in ("ask", "asystent"):
        if not arg:
            replies.append("Użycie: !ask <pytanie>")
        else:
            replies.append("Brak podłączonego AI. To tylko szkic IRC.")
        return {"replies": _limit_lines(replies), "actions": actions}

    if cmd == "seen":
        target = arg.split()[0] if arg else ""
        if not target:
            replies.append("Użycie: !seen <nick>")
        elif target.lower() == nick.lower():
            replies.append(f"{nick}: jesteś tu teraz :)")
        else:
            rec = get_seen(target)
            if not rec:
                replies.append(f"Nie widziałem nicka: {target}")
            else:
                ago = fmt_ago(rec.get("ts", 0))
                where = rec.get("channel", "?")
                what = (rec.get("text") or "").strip()
                if len(what) > 120:
                    what = what[:117] + "..."
                replies.append(f"{rec.get('nick', target)} widziany {ago} na {where}: {what}")
        return {"replies": _limit_lines(replies), "actions": actions}

    if cmd == "tell":
        if not arg or len(arg.split(None, 1)) < 2:
            replies.append("Użycie: !tell <nick> <wiadomość>")
            return {"replies": _limit_lines(replies), "actions": actions}
        target, msg = arg.split(None, 1)
        if target.lower() == nick.lower():
            replies.append("Nie możesz zostawić wiadomości samemu sobie.")
            return {"replies": _limit_lines(replies), "actions": actions}
        add_tell(target, nick, msg, channel)
        replies.append(f"OK, przekażę wiadomość do {target} gdy się odezwie.")
        return {"replies": _limit_lines(replies), "actions": actions}

    # admin
    if cmd in ("say", "join", "part", "quit", "reconnect", "stop"):
        if not is_owner(nick):
            replies.append("Brak uprawnień (OWNER_NICKS).")
            return {"replies": _limit_lines(replies), "actions": actions}

        if cmd == "say":
            if not arg:
                replies.append("Użycie: !say <tekst> albo !say #kanal <tekst>")
                return {"replies": _limit_lines(replies), "actions": actions}
            parts_say = arg.split(None, 1)
            if len(parts_say) == 2 and parts_say[0].startswith("#"):
                actions.append({"type": "privmsg", "target": parts_say[0], "text": parts_say[1]})
                replies.append(f"OK, wysłane na {parts_say[0]}")
            else:
                replies.append(arg)
            return {"replies": _limit_lines(replies), "actions": actions}

        if cmd == "join":
            if not arg:
                replies.append("Użycie: !join <#kanal>")
            else:
                ch = arg.split()[0]
                if not ch.startswith("#"):
                    ch = "#" + ch
                actions.append({"type": "join", "channel": ch})
                replies.append(f"OK, wchodzę na {ch}")
            return {"replies": _limit_lines(replies), "actions": actions}

        if cmd == "part":
            ch = arg.split()[0] if arg else channel
            if not ch.startswith("#"):
                if not arg and not channel.startswith("#"):
                    replies.append("Użycie: !part <#kanal>")
                    return {"replies": _limit_lines(replies), "actions": actions}
                ch = "#" + ch
            actions.append({"type": "part", "channel": ch, "message": "pa"})
            replies.append(f"OK, wychodzę z {ch}")
            return {"replies": _limit_lines(replies), "actions": actions}

        if cmd == "quit":
            actions.append({"type": "quit", "message": arg or "pa"})
            replies.append("OK, rozłączam (proces zostaje).")
            return {"replies": _limit_lines(replies), "actions": actions}

        if cmd == "reconnect":
            actions.append({"type": "reconnect"})
            replies.append("OK, łączę ponownie.")
            return {"replies": _limit_lines(replies), "actions": actions}

        if cmd == "stop":
            actions.append({"type": "stop", "message": arg or "pa"})
            replies.append("OK, zatrzymuję bota.")
            return {"replies": _limit_lines(replies), "actions": actions}

    # nieznana komenda - cisza
    return {"replies": _limit_lines(replies), "actions": actions}
