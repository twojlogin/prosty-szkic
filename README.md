# CzadBot v2 (szkic IRC / minimal)
to jest praca jebanego AI Iceman w wersji free...≥  p.s jebac go
Minimalny szkic bota IRC. Łączy się z serwerem i obsługuje kilka podstawowych komend. To nie jest gotowy bot "do wszystkiego".

> Zrobione z pomocą AI (Iceman, wersja free). Nie wyszło idealnie — README opisuje stan uczciwie.

## Zakres
- Połączenie IRC (preset z `servers.json` lub ręczny host)
- Reconnect + antyflood + CTCP
- Komendy: `!ping`, `!help`, `!wiki <hasło>`, `!seen <nick>`, `!tell <nick> <wiadomość>`, `!serwery`
- Admin (`OWNER_NICKS`): `!say`, `!join`, `!part`, `!quit`

## Czego tu nie ma
- Brak AI
- Brak pluginów `yt/news/crypto/pypi/so/kurs/weather`
- Brak obietnic “bota który umie wszystko”

To jest świadomie mała wersja: mniej funkcji, mniej rzeczy do zepsucia.

## Wymagania
- Python 3.10+
- `requests`

## Instalacja
```bash
git clone https://github.com/twojlogin/czadbot-v2.git
cd czadbot-v2
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Uruchomienie
```bash
# PIRC (preset)
python3 main.py --server pirc --channel "#twojkanal" --nick TwojBot

# lokalny test
python3 main.py --server local --channel "#test" --nick CzadBotTest
```

## Konfiguracja (`.env`)
- `SERVER_PRESET` / `IRC_SERVER` / `IRC_PORT` / `IRC_SSL`
- `IRC_NICK`, `IRC_CHANNELS`
- `OWNER_NICKS` (admin)
- `MAX_REPLY_LINES`, `MAX_REPLY_CHARS`

## Stan / uwagi (uczciwie)
- Bot został uproszczony do minimum, ale **pierwsza wersja miała błąd parsowania PRIVMSG** przez co nie odpowiadał na komendy.
- Błąd wyszedł dopiero po teście end-to-end (mock serwer IRC), nie po samym przeglądzie kodu.
- Wniosek: „przejrzałem kod” albo „skomplikowało się” nie znaczy „działa”. Liczy się test zachowania.
- Nawet po poprawce mogą zostać braki (np. watchdog PING/PONG, obsługa kolizji nicka, SASL).
