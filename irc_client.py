import socket
import ssl
import time
import logging
from typing import Callable, Optional

import config

logger = logging.getLogger(__name__)


class IRCClient:
    def __init__(
        self,
        host: str,
        port: int,
        nick: str,
        realname: str,
        channels: list[str],
        use_ssl: bool = False,
        password: str = "",
        command_handler: Optional[Callable[[str, str, str, str], list[str] | None]] = None,
    ):
        self.host = host
        self.port = port
        self.nick = nick
        self.base_nick = nick
        self.realname = realname
        self.channels = channels
        self.use_ssl = use_ssl
        self.password = password
        self.command_handler = command_handler
        self.sock: Optional[socket.socket] = None
        self.running = False
        self._send_delay = 0.8  # antyflood (sekundy między liniami)
        self._last_activity = 0.0
        self._nick_tries = 0
        self.ping_timeout = 300

    def connect(self):
        raw = socket.create_connection((self.host, self.port), timeout=20)
        raw.settimeout(60)
        if self.use_ssl:
            ctx = ssl.create_default_context()
            self.sock = ctx.wrap_socket(raw, server_hostname=self.host)
        else:
            self.sock = raw
        logger.info("Połączono z %s:%s (ssl=%s)", self.host, self.port, self.use_ssl)

        self._last_activity = time.time()
        self._nick_tries = 0
        self.nick = self.base_nick
        if self.password:
            self._send(f"PASS {self.password}")
        self._send(f"NICK {self.nick}")
        self._send(f"USER {self.nick} 0 * :{self.realname}")

    def _send(self, line: str):
        if not self.sock:
            return
        data = (line + "\r\n").encode("utf-8", errors="replace")
        self.sock.sendall(data)
        logger.debug(">> %s", line)

    def send_privmsg(self, target: str, text: str):
        # jedna linia PRIVMSG
        text = text.replace("\r", " ").replace("\n", " ").strip()
        if not text:
            return
        # bezpieczny limit długości
        max_len = config.MAX_REPLY_CHARS
        if len(text) > max_len:
            text = text[: max_len - 3] + "..."
        # antyflood: prosty delay
        time.sleep(self._send_delay)
        self._send(f"PRIVMSG {target} :{text}")

    def send_notice(self, target: str, text: str):
        text = text.replace("\r", " ").replace("\n", " ").strip()
        if not text:
            return
        self._send(f"NOTICE {target} :{text}")

    def join_channels(self):
        for ch in self.channels:
            ch = ch.strip()
            if not ch:
                continue
            if not ch.startswith("#"):
                ch = "#" + ch
            self._send(f"JOIN {ch}")
            logger.info("JOIN %s", ch)
            time.sleep(0.5)

    def _decode(self, data: bytes) -> str:
        for enc in ("utf-8", "cp1250", "iso-8859-2", "latin-1"):
            try:
                return data.decode(enc)
            except Exception:
                continue
        return data.decode("utf-8", errors="replace")

    def _handle_line(self, line: str):
        self._last_activity = time.time()
        logger.debug("<< %s", line)
        if line.startswith("PING"):
            payload = line[5:].strip()
            if payload.startswith(":"):
                payload = payload[1:]
            self._send(f"PONG :{payload}")
            return

        # :nick!user@host PRIVMSG #chan :message
        if " PRIVMSG " not in line:
            # auto-join po 001
            if " 001 " in line:
                self.join_channels()
            # nick in use
            if " 433 " in line:
                self._nick_tries += 1
                if self._nick_tries <= 3:
                    self.nick = f"{self.base_nick}{'_' * self._nick_tries}"
                else:
                    self.nick = f"{self.base_nick}{int(time.time()) % 1000}"
                logger.warning("Nick zajęty, próbuję: %s", self.nick)
                self._send(f"NICK {self.nick}")
            # KICK: usuń kanał ze stanu
            if " KICK " in line:
                try:
                    parts = line.split()
                    kicked_channel = parts[2] if len(parts) > 2 else ""
                    if kicked_channel.startswith("#"):
                        self.channels = [c for c in self.channels if c.lower() != kicked_channel.lower()]
                        logger.warning("Wyrzucono z %s", kicked_channel)
                except Exception:
                    pass
            return

        try:
            # :nick!user@host PRIVMSG target :message
            if line.startswith(":"):
                prefix, command, trailing = line[1:].split(" ", 2)
            else:
                prefix, command, trailing = "", "", line
            nick = prefix.split("!")[0] if prefix else "?"
            if command.upper() != "PRIVMSG":
                return
            # trailing: "#chan :hello" albo "nick :hello"
            if " :" in trailing:
                target, msg = trailing.split(" :", 1)
            else:
                parts = trailing.split(None, 1)
                target = parts[0] if parts else ""
                msg = parts[1] if len(parts) > 1 else ""
            target = target.strip()
            msg = msg.strip()
        except Exception:
            return

        # odpowiadaj na kanale lub w prywatnej wiadomości
        reply_to = target if target.startswith("#") else nick

        # CTCP (VERSION/PING/TIME) - odpowiadaj NOTICE
        if msg.startswith("\x01") and msg.endswith("\x01"):
            ctcp_cmd = msg.strip("\x01").upper()
            if ctcp_cmd == "VERSION":
                self.send_notice(nick, "\x01VERSION irc-szkic (Python)\x01")
            elif ctcp_cmd == "TIME":
                self.send_notice(nick, f"\x01TIME {time.strftime('%a %b %d %H:%M:%S %Y')}\x01")
            elif ctcp_cmd.startswith("PING"):
                self.send_notice(nick, f"\x01{msg.strip(chr(1))}\x01")
            return

        if not self.command_handler:
            return

        try:
            result = self.command_handler(nick, target, msg, reply_to)
        except Exception as e:
            logger.error("Błąd command_handler: %s", e)
            return

        # obsługa nowego formatu (dict) i starego (lista)
        replies = []
        actions = []
        if isinstance(result, dict):
            replies = result.get("replies") or []
            actions = result.get("actions") or []
        elif isinstance(result, list):
            replies = result

        for r in replies[: config.MAX_REPLY_LINES]:
            self.send_privmsg(reply_to, r)
            time.sleep(self._send_delay)

        for action in actions:
            try:
                self._handle_action(action)
            except Exception as e:
                logger.error("Błąd akcji %s: %s", action, e)

    def _handle_action(self, action: dict):
        atype = (action or {}).get("type")
        if atype == "join":
            ch = action.get("channel", "")
            if ch:
                if not ch.startswith("#"):
                    ch = "#" + ch
                self._send(f"JOIN {ch}")
                if ch.lower() not in [c.lower() for c in self.channels]:
                    self.channels.append(ch)
        elif atype == "part":
            ch = action.get("channel", "")
            msg = action.get("message", "pa")
            if ch:
                if not ch.startswith("#"):
                    ch = "#" + ch
                self._send(f"PART {ch} :{msg}")
                self.channels = [c for c in self.channels if c.lower() != ch.lower()]
        elif atype == "quit":
            msg = action.get("message", "pa")
            self.running = False
            try:
                self._send(f"QUIT :{msg}")
            finally:
                try:
                    if self.sock:
                        self.sock.close()
                except Exception:
                    pass

    def run_forever(self):
        self.running = True
        backoff = 5
        while self.running:
            try:
                self.connect()
                buf = b""
                backoff = 5
                while self.running:
                    try:
                        chunk = self.sock.recv(4096)
                    except socket.timeout:
                        if time.time() - self._last_activity > self.ping_timeout:
                            raise TimeoutError("Brak aktywności serwera (PING timeout)")
                        continue
                    if not chunk:
                        raise ConnectionError("Połączenie zamknięte przez serwer")
                    buf += chunk
                    if len(buf) > 65536:
                        logger.warning("Zbyt duży bufor bez nowej linii, zrzucam.")
                        buf = b""
                        continue
                    while b"\r\n" in buf:
                        raw_line, buf = buf.split(b"\r\n", 1)
                        line = self._decode(raw_line).strip()
                        if line:
                            self._handle_line(line)
            except KeyboardInterrupt:
                logger.info("Przerwano (Ctrl+C).")
                self.running = False
                break
            except Exception as e:
                logger.error("Błąd połączenia: %s", e)
                if not self.running:
                    break
                logger.info("Ponawiam po %ss...", backoff)
                time.sleep(backoff)
                backoff = min(backoff * 2, 60)
            finally:
                try:
                    if self.sock:
                        self.sock.close()
                except Exception:
                    pass
                self.sock = None

    def stop(self):
        self.running = False
        try:
            if self.sock:
                self._send("QUIT :pa")
                self.sock.close()
        except Exception:
            pass
