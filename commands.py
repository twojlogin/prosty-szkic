import config
from plugins.wiki import cmd_wiki
from storage import record_seen, get_seen, add_tell, pop_tells, fmt_ago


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


def is_owner(nick: str) -> bool:
    owners = getattr(config, "OWNER_NICKS", []) or []
    return (nick or "").lower() in owners


def handle_message(prefix: str, message: str, nick: str, channel: str) -> dict:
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

    # komendy tylko dla ownera
    if not is_owner(nick):
        return {"replies": _limit_lines(replies), "actions": actions}

    parts = raw.split(None, 1)
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if cmd in ("help", "pomoc", "komendy"):
        replies.append("Komendy: !ping | !about | !wiki <hasło> | !seen <nick> | !tell <nick> <msg> | !serwery")
        if is_owner(nick):
            replies.append("Admin: !say <tekst> | !join <#kanal> | !part [#kanal] | !quit [powód]")
        return {"replies": _limit_lines(replies), "actions": actions}

    if cmd == "ping":
        replies.append("pong")
        return {"replies": _limit_lines(replies), "actions": actions}

    if cmd == "about":
        replies.append("prosty-szkic (Python/IRC) | https://github.com/twojlogin/prosty-szkic")
        return {"replies": _limit_lines(replies), "actions": actions}

    if cmd in ("wiki", "wikipedia"):
        replies.append(cmd_wiki(arg))
        return {"replies": _limit_lines(replies), "actions": actions}

    if cmd in ("serwery", "servers"):
        presets = config.SERVER_PRESETS
        if not presets:
            replies.append("Brak zdefiniowanych serwerów w servers.json")
        else:
            names = ", ".join(f"{k} ({v.get('host')})" for k, v in presets.items())
            replies.append(f"Serwery: {names}")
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
    if cmd in ("say", "join", "part", "quit"):
        if not is_owner(nick):
            replies.append("Brak uprawnień (OWNER_NICKS).")
            return {"replies": _limit_lines(replies), "actions": actions}

        if cmd == "say":
            replies.append(arg if arg else "Użycie: !say <tekst>")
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
                ch = "#" + ch
            actions.append({"type": "part", "channel": ch, "message": "pa"})
            replies.append(f"OK, wychodzę z {ch}")
            return {"replies": _limit_lines(replies), "actions": actions}

        if cmd == "quit":
            actions.append({"type": "quit", "message": arg or "pa"})
            replies.append("OK, schodzę.")
            return {"replies": _limit_lines(replies), "actions": actions}

    # nieznana komenda - cisza
    return {"replies": _limit_lines(replies), "actions": actions}
