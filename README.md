# prosty-szkic (minimal)
to jest praca jebanego AI Iceman w wersji free...≥  p.s jebac go
Minimalny szkic (Python). Łączy się z serwerem i obsługuje kilka podstawowych komend. To nie jest gotowy projekt "do wszystkiego".

> Podpis: zrobione z pomocą AI (Iceman / model iceman-free, OpenCode). Nie wyszło idealnie — błędy i ograniczenia są opisane niżej.

## Zakres
- Połączenie IRC (preset z `servers.json` lub ręczny host)
- Reconnect + antyflood + CTCP
- Komendy: `!ping`, `!help`, `!wiki <hasło>`, `!seen <nick>`, `!tell <nick> <wiadomość>`, `!serwery`
- Admin (`OWNER_NICKS`): `!say`, `!join`, `!part`, `!quit`

## Czego tu nie ma
- Brak AI
- Brak pluginów `yt/news/crypto/pypi/so/kurs/weather`
- Brak obietnic "robi wszystko"

To jest świadomie mała wersja: mniej funkcji, mniej rzeczy do zepsucia.

## Wymagania
- Python 3.10+
- `requests`

## Instalacja
```bash
git clone https://github.com/twojlogin/prosty-szkic.git
cd prosty-szkic
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Uruchomienie
```bash
# PIRC (preset) - kanał ustaw w .env (IRC_CHANNELS)
python3 main.py --server pirc --nick TwojNick

# lokalny test
python3 main.py --server local --nick TestNick
```

## Konfiguracja (`.env`)
- `SERVER_PRESET` / `IRC_SERVER` / `IRC_PORT` / `IRC_SSL`
- `IRC_NICK`, `IRC_CHANNELS`
- `OWNER_NICKS` (admin)
- `MAX_REPLY_LINES`, `MAX_REPLY_CHARS`

## Stan / uwagi (uczciwie)
- Projekt został uproszczony do minimum, ale **pierwsza wersja miała błąd parsowania PRIVMSG** przez co nie odpowiadał na komendy.
- Błąd wyszedł dopiero po teście end-to-end (mock serwer IRC), nie po samym przeglądzie kodu.
- Wniosek: „przejrzałem kod” albo „skomplikowało się” nie znaczy „działa”. Liczy się test zachowania.
- Potem dopięto watchdog PING/PONG i prostszą obsługę kolizji nicka, ale nadal mogą zostać braki (np. SASL/NickServ, pełna obsługa IRC).
- Pliki testów zostały usunięte na życzenie. Brak testów = brak automatycznego sprawdzania po zmianach.
- Uczciwie o testach: testy mają sens tylko gdy sprawdzają realne zachowanie (prawdziwy scenariusz/protokół). Same „zielone testy” lokalnie nic nie znaczą, jeśli nie pokrywają tego, co ma działać naprawdę.
