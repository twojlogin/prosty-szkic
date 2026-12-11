# CzadBot v2 (minimal)

Prosty bot IRC. Celowo ograniczony do małego zakresu, który da się uruchomić i przetestować bez kombinowania.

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
