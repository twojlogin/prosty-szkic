import random
import time


class CTCPHandler:
    def __init__(self):
        self.irc_clients = [
            "HexChat 2.16.1 / Windows 10",
            "mIRC 7.72 / Windows 11",
            "WeeChat 4.3 / Linux",
            "irssi 1.4.5 / Debian",
        ]

    def handle(self, nick: str, ctcp_command: str) -> str | None:
        cmd = (ctcp_command or "").strip()
        upper = cmd.upper()
        if upper == "VERSION":
            return f"\x01VERSION {random.choice(self.irc_clients)}\x01"
        if upper == "TIME":
            return f"\x01TIME {time.strftime('%a %b %d %H:%M:%S %Y %Z')}\x01"
        if upper.startswith("PING"):
            # echo
            return f"\x01{cmd}\x01"
        if upper == "CLIENTINFO":
            return "\x01CLIENTINFO VERSION TIME PING CLIENTINFO\x01"
        return None


ctcp_handler = CTCPHandler()
