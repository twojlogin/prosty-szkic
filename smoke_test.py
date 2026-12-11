#!/usr/bin/env python3
"""Minimalny smoke test: mock IRC server + sprawdzenie czy klient odpowiada."""
import os, signal, socket, subprocess, sys, threading, time


def run():
    port = 16670
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(1)
    srv.settimeout(10)

    received = []
    def server():
        conn, _ = srv.accept()
        conn.settimeout(5)
        def send(s): conn.sendall((s + "\r\n").encode())
        buf = b""
        time.sleep(0.5)
        try:
            conn.settimeout(0.5); buf += conn.recv(4096)
        except Exception: pass
        conn.settimeout(5)
        send(":mock 001 CzadTest :welcome")
        time.sleep(1)
        try:
            conn.settimeout(0.5); buf += conn.recv(4096)
        except Exception: pass
        send(":arek!a@host PRIVMSG #test :!ping")
        time.sleep(1)
        try:
            conn.settimeout(1); buf += conn.recv(4096)
        except Exception: pass
        received.append(buf.decode(errors="replace"))
        try: conn.close()
        except Exception: pass
        try: srv.close()
        except Exception: pass

    t = threading.Thread(target=server, daemon=True)
    t.start()

    env = os.environ.copy()
    env["IRC_CHANNELS"] = "#test"
    env["DATA_FILE"] = "/tmp/irc_szkic_smoke.json"
    try: os.remove(env["DATA_FILE"])
    except Exception: pass

    p = subprocess.Popen(
        [sys.executable, "main.py", "--host", "127.0.0.1", "--port", str(port), "--no-ssl", "--nick", "CzadTest"],
        cwd=os.path.dirname(__file__) or ".",
        env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    time.sleep(4)
    p.send_signal(signal.SIGINT)
    try:
        p.communicate(timeout=3)
    except Exception:
        p.kill(); p.communicate()
    t.join(timeout=2)

    traffic = received[0] if received else ""
    ok = "PRIVMSG #test :pong" in traffic
    print("PASS" if ok else "FAIL")
    if not ok:
        print("--- traffic ---")
        print(traffic)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(run())
