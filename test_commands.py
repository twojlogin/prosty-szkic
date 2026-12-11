#!/usr/bin/env python3
"""Testy jednostkowe handlera komend (bez sieci/IRC)."""
import os
import sys
import tempfile
import importlib

# Izolowany DATA_FILE per run
_tmp = tempfile.NamedTemporaryFile(delete=False)
_tmp.close()
os.environ["DATA_FILE"] = _tmp.name

import config
import storage
importlib.reload(config)
importlib.reload(storage)
from commands import handle_message

P = "!"


def reset():
    try:
        os.remove(os.environ["DATA_FILE"])
    except Exception:
        pass


def t(name, fn):
    try:
        reset()
        fn()
        print(f"OK  - {name}")
        return True
    except Exception as e:
        print(f"BAD - {name}: {e}")
        return False


def eq(a, b):
    assert a == b, f"{a!r} != {b!r}"


def has(items, needle):
    assert any(needle in str(x) for x in items), f"{needle!r} not in {items!r}"


results = []

results.append(t("ping zwraca pong", lambda: eq(handle_message(P, "!ping", "arek", "#test")["replies"], ["pong"])))
results.append(t("help zwraca liste komend", lambda: has(handle_message(P, "!help", "arek", "#test")["replies"], "!ping")))
results.append(t("help nie pokazuje admina zwyklemu userowi", lambda: eq(any("Admin:" in r for r in handle_message(P, "!help", "arek", "#test")["replies"]), False)))
results.append(t("brak prefiksu = brak odpowiedzi", lambda: eq(handle_message(P, "ping", "arek", "#test")["replies"], [])))
results.append(t("pusty command po prefiksie = brak odpowiedzi", lambda: eq(handle_message(P, "!", "arek", "#test")["replies"], [])))
results.append(t("nieznana komenda = cisza", lambda: eq(handle_message(P, "!asdasd", "arek", "#test")["replies"], [])))
results.append(t("seen bez argumentu", lambda: has(handle_message(P, "!seen", "arek", "#test")["replies"], "Użycie")))
results.append(t("seen self", lambda: has(handle_message(P, "!seen arek", "arek", "#test")["replies"], "jesteś tu teraz")))
results.append(t("seen nieznany nick", lambda: has(handle_message(P, "!seen nikt", "arek", "#test")["replies"], "Nie widziałem")))
results.append(t("seen znany nick po aktywnosci", lambda: (
    handle_message(P, "hej", "bob", "#test"),
    has(handle_message(P, "!seen bob", "arek", "#test")["replies"], "widziany")
)[-1]))
results.append(t("tell bez argumentu", lambda: has(handle_message(P, "!tell", "arek", "#test")["replies"], "Użycie")))
results.append(t("tell bez wiadomosci", lambda: has(handle_message(P, "!tell bob", "arek", "#test")["replies"], "Użycie")))
results.append(t("tell self", lambda: has(handle_message(P, "!tell arek hej", "arek", "#test")["replies"], "samemu sobie")))
results.append(t("tell zapisuje i dostarcza", lambda: (
    eq(handle_message(P, "!tell bob hejka", "arek", "#test")["replies"], ["OK, przekażę wiadomość do bob gdy się odezwie."]),
    has(handle_message(P, "siema", "bob", "#test")["replies"], "hejka")
)[-1]))
results.append(t("serwery zwraca liste", lambda: has(handle_message(P, "!serwery", "arek", "#test")["replies"], "Serwery")))
results.append(t("admin say bez ownera = brak uprawnien", lambda: has(handle_message(P, "!say yo", "arek", "#test")["replies"], "Brak uprawnień")))
results.append(t("admin join bez ownera = brak uprawnien", lambda: has(handle_message(P, "!join #x", "arek", "#test")["replies"], "Brak uprawnień")))
results.append(t("admin part bez ownera = brak uprawnien", lambda: has(handle_message(P, "!part #x", "arek", "#test")["replies"], "Brak uprawnień")))
results.append(t("admin quit bez ownera = brak uprawnien", lambda: has(handle_message(P, "!quit", "arek", "#test")["replies"], "Brak uprawnień")))

# owner tests
os.environ["OWNER_NICKS"] = "arek"
importlib.reload(config)
import commands
importlib.reload(commands)
from commands import handle_message as hm_owner

results.append(t("owner help pokazuje admin", lambda: has(hm_owner(P, "!help", "arek", "#test")["replies"], "Admin:")))
results.append(t("owner say zwraca tekst", lambda: eq(hm_owner(P, "!say hello", "arek", "#test")["replies"], ["hello"])))
results.append(t("owner join dodaje akcje", lambda: eq(hm_owner(P, "!join kanal", "arek", "#test")["actions"], [{"type":"join","channel":"#kanal"}])))
results.append(t("owner join bez argumentu", lambda: has(hm_owner(P, "!join", "arek", "#test")["replies"], "Użycie")))
results.append(t("owner part domyslnie biezacy kanal", lambda: eq(hm_owner(P, "!part", "arek", "#test")["actions"][0]["channel"], "#test")))
results.append(t("owner quit dodaje akcje quit", lambda: eq(hm_owner(P, "!quit pa", "arek", "#test")["actions"], [{"type":"quit","message":"pa"}])))

# wiki usage (bez sieci) - tylko brak argumentu
os.environ["OWNER_NICKS"] = ""
importlib.reload(config); importlib.reload(commands)
from commands import handle_message as hm2
results.append(t("wiki bez argumentu", lambda: has(hm2(P, "!wiki", "arek", "#test")["replies"], "Użycie")))
results.append(t("ping z innym prefixem nie dziala", lambda: eq(hm2(".", "!ping", "arek", "#test")["replies"], [])))

passed = sum(results)
total = len(results)
print(f"\n{passed}/{total} PASS")
sys.exit(0 if passed == total else 1)
