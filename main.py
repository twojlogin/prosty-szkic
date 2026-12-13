#!/usr/bin/env python3
import argparse
import logging
import os
import re
import sys
from pathlib import Path

import config
from irc_client import IRCClient
from commands import handle_message


class _RedactIPFilter(logging.Filter):
    _re = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
            red = self._re.sub('[REDACTED_IP]', msg)
            if red != msg:
                record.msg = red
                record.args = ()
        except Exception:
            pass
        return True


def parse_args():
    p = argparse.ArgumentParser(
        description="irc-szkic - prosty klient IRC, komendy: !help !about !time !uptime !wiki !ask !seen !tell"
    )
    p.add_argument("--server", help="Nazwa presetu z servers.json (np. pirc, libera, local)")
    p.add_argument("--host", help="Adres serwera IRC (ręcznie)")
    p.add_argument("--port", type=int, help="Port IRC")
    p.add_argument("--ssl", action="store_true", help="Użyj SSL")
    p.add_argument("--no-ssl", action="store_true", help="Wyłącz SSL")
    p.add_argument("--nick", help="Nick")
    p.add_argument("--list-servers", action="store_true", help="Pokaż listę serwerów i wyjdź")
    return p.parse_args()


def _acquire_lock():
    lock_path = Path(config.DATA_FILE).with_suffix(".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    f = open(lock_path, "a+")
    try:
        import fcntl
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except Exception:
        print(f"Inna instancja już działa (lock: {lock_path}).")
        sys.exit(1)
    f.seek(0)
    f.truncate()
    f.write(str(os.getpid()))
    f.flush()
    return f


def main():
    args = parse_args()
    _lock = _acquire_lock()

    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    _rf = _RedactIPFilter()
    for h in logging.getLogger().handlers:
        h.addFilter(_rf)
    log = logging.getLogger("irc-szkic")

    if args.list_servers:
        for name, v in config.PRESETS.items():
            host = v.get('host'); port = v.get('port', 6667); ssl = 'ssl' if v.get('ssl') else 'plain'
            print(f"- {name:10s} {host}:{port} {ssl}")
        return 0

    # bazowo z config (env + preset)
    preset_name = args.server or config.SERVER_PRESET
    preset = config.PRESETS.get(preset_name, {})

    host = args.host or (preset.get("host") if args.server else None) or config.IRC_SERVER
    port = args.port or (preset.get("port") if args.server and not args.host else None) or config.IRC_PORT
    if args.ssl:
        use_ssl = True
    elif args.no_ssl:
        use_ssl = False
    elif args.server and not args.host:
        use_ssl = bool(preset.get("ssl", False))
    else:
        use_ssl = config.IRC_SSL

    nick = args.nick or config.IRC_NICK
    channels = list(config.IRC_CHANNELS)

    # normalizuj kanały
    norm_channels = []
    for c in channels:
        c = c.strip()
        if not c:
            continue
        if not c.startswith("#"):
            c = "#" + c
        norm_channels.append(c)
    channels = norm_channels or []

    log.info("=== irc-szkic (IRC) ===")
    log.info("Serwer: %s:%s ssl=%s", host, port, use_ssl)
    log.info("Nick: %s", nick)
    log.info("Kanały: %s", ", ".join(channels) if channels else "(brak)")
    log.info("Prefix komend: %s", config.CMD_PREFIX)

    def on_message(nick_from: str, target: str, message: str, reply_to: str, joined_channels=None):
        return handle_message(config.CMD_PREFIX, message, nick_from, target, joined_channels=joined_channels)

    client = IRCClient(
        host=host,
        port=port,
        nick=nick,
        realname=config.IRC_REALNAME,
        channels=channels,
        use_ssl=use_ssl,
        password=config.IRC_PASSWORD,
        command_handler=on_message,
    )

    try:
        client.run_forever()
    except KeyboardInterrupt:
        log.info("Zatrzymano.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
