#!/usr/bin/env python3
import argparse
import logging
import os
import sys
from pathlib import Path

import config
from irc_client import IRCClient
from commands import handle_message


def parse_args():
    p = argparse.ArgumentParser(
        description="irc-szkic - prosty klient IRC, komendy: !ping !help !wiki !seen !tell"
    )
    p.add_argument("--server", help="Nazwa presetu z servers.json (np. pirc, libera, local)")
    p.add_argument("--host", help="Adres serwera IRC (ręcznie)")
    p.add_argument("--port", type=int, help="Port IRC")
    p.add_argument("--ssl", action="store_true", help="Użyj SSL")
    p.add_argument("--no-ssl", action="store_true", help="Wyłącz SSL")
    p.add_argument("--nick", help="Nick")
    p.add_argument("--list-servers", action="store_true", help="Pokaż listę serwerów z servers.json i wyjdź")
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
    log = logging.getLogger("irc-szkic")

    if args.list_servers:
        presets = config.SERVER_PRESETS
        if not presets:
            print("Brak servers.json lub brak wpisów.")
            return 0
        print("Dostępne serwery (servers.json):")
        for k, v in presets.items():
            print(f"  - {k}: {v.get('name','')}  {v.get('host')}:{v.get('port')} ssl={v.get('ssl')}  kanały={v.get('channels')}")
        print("\nUżycie:")
        print("  python main.py --server pirc")
        print("  python main.py --host irc.pirc.pl --port 6667 --nick MojNick  (kanał ustaw przez IRC_CHANNELS w .env)")
        return 0

    # bazowo z config (env + preset)
    preset_name = args.server or config.SERVER_PRESET
    preset = config.SERVER_PRESETS.get(preset_name, {})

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
    if args.server and not os_env_channels_override():
        channels = preset.get("channels", config.IRC_CHANNELS)
    else:
        channels = config.IRC_CHANNELS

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

    def on_message(nick_from: str, target: str, message: str, reply_to: str):
        return handle_message(config.CMD_PREFIX, message, nick_from, target)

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


def os_env_channels_override() -> bool:
    # jeśli user ustawił IRC_CHANNELS w env, nie nadpisuj presetem przy --server
    import os
    return bool(os.getenv("IRC_CHANNELS", "").strip())


if __name__ == "__main__":
    sys.exit(main())
