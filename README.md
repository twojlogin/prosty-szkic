# CzadBot v2 (prosty IRC bot)

Mały bot IRC pod PIRC i inne serwery. Bez AI, bez kluczy, bez śmieci.

## Komendy
- `!ping` — pong
- `!help` — lista komend
- `!wiki <hasło>` — krótki opis z Wikipedii (PL, fallback EN)
- `!seen <nick>` — kiedy nick był ostatnio widziany
- `!tell <nick> <wiadomość>` — przekaże wiadomość gdy nick coś napisze
- `!serwery` — lista presetów z `servers.json`

### Admin (tylko `OWNER_NICKS` z `.env`)
- `!say <tekst>`
- `!join <#kanal>`
- `!part [#kanal]`
- `!quit [powód]`

## Wymagania
- Python 3.10+
- `requests` (tylko do `!wiki`)

## Instalacja
```bash
cd czadbot_v2
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Uruchomienie
```bash
# preset z servers.json
python3 main.py --server pirc --channel "#twojkanal" --nick TwojBot

# lokalny test (ngircd)
python3 main.py --server local --channel "#test" --nick CzadBotTest

# ręcznie
python3 main.py --host irc.pirc.pl --port 6667 --channel "#test" --nick CzadBot
```

Lista presetów:
```bash
python3 main.py --list-servers
```

## Uwagi
- Odpowiedzi są krótkie (antyflood).
- `!seen` / `!tell` zapisują stan lokalnie do `data.json`.
- Na start trzymaj mało komend i testuj na kanale testowym.
