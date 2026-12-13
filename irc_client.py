import socket
import ssl
import time
import logging
import threading
from queue import SimpleQueue, Empty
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
        self._join_after = None
        self._join_retry_count = 0
        self._outbox: SimpleQueue[tuple[str, str]] = SimpleQueue()
        self._out_history: dict[str, list[float]] = {}
        self._out_last: dict[str, float] = {}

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
        self._join_after = None
        self._join_retry_count = 0
        self._outbox: SimpleQueue[tuple[str, str]] = SimpleQueue()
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
        if line.upper().startswith("PASS "):
            logger.debug(">> PASS ***")
        else:
            logger.debug(">> %s", line)

    def _can_send_to(self, target: str) -> bool:
        now = time.time()
        key = (target or "").lower()
        last = self._out_last.get(key, 0.0)
        if now - last < 1.0:
            return False
        hist = [t for t in self._out_history.get(key, []) if now - t < 15]
        if len(hist) >= 4:
            self._out_history[key] = hist
            return False
        hist.append(now)
        self._out_history[key] = hist
        self._out_last[key] = now
        return True

    def send_privmsg(self, target: str, text: str):
        # jedna linia PRIVMSG
        text = text.replace("\r", " ").replace("\n", " ").strip()
        if not text:
            return
        if not self._can_send_to(target):
            logger.warning("Flood protection: pomijam wiadomość do %s", target)
            return
        # bezpieczny limit długości
        max_len = config.MAX_REPLY_CHARS
        if len(text) > max_len:
            text = text[: max_len - 3] + "..."
        self._send(f"PRIVMSG {target} :{text}")

    def send_notice(self, target: str, text: str):
        text = text.replace("\r", " ").replace("\n", " ").strip()
        if not text:
            return
        self._send(f"NOTICE {target} :{text}")

    def join_channels(self):
        normalized = []
        for ch in self.channels:
            ch = ch.strip()
            if not ch:
                continue
            if not ch.startswith("#"):
                ch = "#" + ch
            normalized.append(ch)
            self._send(f"JOIN {ch}")
            logger.info("JOIN %s", ch)
            time.sleep(0.5)
        # zachowaj znormalizowane nazwy
        seen = set()
        uniq = []
        for ch in normalized:
            k = ch.lower()
            if k in seen:
                continue
            seen.add(k)
            uniq.append(ch)
        if uniq:
            self.channels = uniq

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
            # auto-join po 001 (z opóźnieniem, bo niektóre sieci wymagają odczekania)
            if " 001 " in line:
                self._join_retry_count = 0
                self._join_after = time.time() + 16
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
            # 421 JOIN ... (np. PIRC: "musisz być połączony 15s") -> ponów JOIN
            if " 421 " in line and "JOIN" in line.upper():
                logger.warning("JOIN odrzucony (421), ponawiam za 20s")
                self._join_after = time.time() + 20
            # potwierdzenie JOIN
            if " 366 " in line:
                try:
                    parts = line.split()
                    ch = parts[3] if len(parts) > 3 else "?"
                    logger.info("Potwierdzony JOIN %s", ch)
                    owners = getattr(config, "OWNER_NICKS", []) or []
                    if owners:
                        self.send_notice(owners[0], f"JOIN OK: {ch}")
                except Exception:
                    pass
            # błędy JOIN (ban/invite/key/full/no such channel/too many) - usuń kanał ze stanu
            if any(code in line for code in (" 471 ", " 473 ", " 474 ", " 475 ", " 403 ", " 405 ")):
                try:
                    parts = line.split()
                    bad_channel = parts[3] if len(parts) > 3 else ""
                    if bad_channel.startswith("#"):
                        self.channels = [c for c in self.channels if c.lower() != bad_channel.lower()]
                        logger.warning("Nie mogę wejść na %s: %s", bad_channel, line)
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
                self.send_notice(nick, "\x01VERSION chuj w dupe policji\x01")
            elif ctcp_cmd == "TIME":
                self.send_notice(nick, f"\x01TIME {time.strftime('%a %b %d %H:%M:%S %Y')}\x01")
            elif ctcp_cmd.startswith("PING"):
                self.send_notice(nick, f"\x01{msg.strip(chr(1))}\x01")
            return

        if not self.command_handler:
            return

        try:
            try:
                result = self.command_handler(nick, target, msg, reply_to, list(self.channels))
            except TypeError:
                result = self.command_handler(nick, target, msg, reply_to)
        except Exception as e:
            logger.error("Błąd command_handler: %s", e)
            return

        # obsługa nowego formatu (dict) i starego (lista)
        replies = []
        actions = []
        target_override = None
        if isinstance(result, dict):
            replies = result.get("replies") or []
            actions = result.get("actions") or []
            target_override = result.get("reply_to")
        elif isinstance(result, list):
            replies = result

        out_target = target_override or reply_to
        for r in replies[: config.MAX_REPLY_LINES]:
            self.send_privmsg(out_target, r)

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
        elif atype == "privmsg":
            target = (action.get("target") or "").strip()
            text = (action.get("text") or "").strip()
            if target and text:
                if not target.startswith("#"):
                    target = "#" + target
                self.send_privmsg(target, text)
        elif atype == "wiki":
            target = (action.get("target") or "").strip()
            term = (action.get("term") or "").strip()
            if target and term:
                if getattr(self, "_wiki_threads", 0) >= 3:
                    self._outbox.put((target, "Wiki: chwilowo za dużo zapytań, spróbuj za moment."))
                    return
                self._wiki_threads = getattr(self, "_wiki_threads", 0) + 1
                def _run():
                    try:
                        from plugins.wiki import cmd_wiki
                        res = cmd_wiki(term)
                    except Exception:
                        res = f"Błąd wiki: {term}"
                    finally:
                        self._wiki_threads = max(0, getattr(self, "_wiki_threads", 1) - 1)
                    self._outbox.put((target, res))
                threading.Thread(target=_run, daemon=True).start()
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
        elif atype == "reconnect":
            try:
                if self.sock:
                    self.sock.close()
            except Exception:
                pass
        elif atype == "stop":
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
                if self._manual_disconnect:
                    time.sleep(2)
                    continue
                self.connect()
                buf = b""
                backoff = 5
                while self.running and not self._manual_disconnect:
                    if self._join_after and time.time() >= self._join_after:
                        self._join_after = None
                        self.join_channels()
                    # wysyłka wyników z wątków (np. wiki)
                    try:
                        while True:
                            target, text = self._outbox.get_nowait()
                            self.send_privmsg(target, text)
                    except Empty:
                        pass
                    try:
                        self.sock.settimeout(5)
                        chunk = self.sock.recv(4096)
                    except socket.timeout:
                        if self._join_after and time.time() >= self._join_after:
                            self._join_after = None
                            self.join_channels()
                        try:
                            while True:
                                target, text = self._outbox.get_nowait()
                                self.send_privmsg(target, text)
                        except Empty:
                            pass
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
                if self._manual_disconnect:
                    pass
                else:
                    logger.error("Błąd połączenia: %s", e)
                if not self.running:
                    break
                if not self._manual_disconnect:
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
