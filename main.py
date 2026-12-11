#!/usr/bin/env python3
import argparse
import logging
import sys

import config
from irc_client import IRCClient
from commands import handle_message


def parse_args():
    p = argparse.ArgumentParser(
        description="CzadBot - prosty bot IRC (eggdrop-style), darmowe komendy: !pogoda !wiki !crypto !news !yt"
    )
    p.add_argument("--server", help="Nazwa presetu z servers.json (np. pirc, libera, local)")
    p.add_argument("--host", help="Adres serwera IRC (ręcznie)")
    p.add_argument("--port", type=int, help="Port IRC")
    p.add_argument("--ssl", action="store_true", help="Użyj SSL")
    p.add_argument("--no-ssl", action="store_true", help="Wyłącz SSL")
    p.add_argument("--nick", help="Nick bota")
    p.add_argument("--channel", action="append", help="Kanał (można podać wiele razy), np. --channel #test")
    p.add_argument("--list-servers", action="store_true", help="Pokaż listę serwerów z servers.json i wyjdź")
    return p.parse_args()


def main():
    args = parse_args()

    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    log = logging.getLogger("czadbot")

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
        print("  python main.py --host irc.pirc.pl --port 6667 --channel '#test' --nick MojBot")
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
    if args.channel:
        channels = args.channel
    elif args.server and not os_env_channels_override():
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
    channels = norm_channels or ["#test"]

    log.info("=== CzadBot v2 (IRC) ===")
    log.info("Serwer: %s:%s ssl=%s", host, port, use_ssl)
    log.info("Nick: %s", nick)
    log.info("Kanały: %s", ", ".join(channels))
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
