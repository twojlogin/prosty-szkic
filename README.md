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

## Błędy / braki
### Naprawione
- zły parsing `PRIVMSG` — bot nie odpowiadał na komendy
- brak watchdoga PING/PONG (martwe połączenie mogło wisieć)
- słaba obsługa kolizji nicka
- `!join/!part` nie aktualizowały listy kanałów
- brak limitu bufora odbioru
- możliwość odpalenia wielu instancji `main.py`
- README opisywał stan niezgodny z kodem

### Nadal obecne / niepotwierdzone
- flood protection może uciszyć normalną odpowiedź
- brak SASL/NickServ
- niepełna obsługa IRC (KICK/MODE/ERROR/itd.)
- brak potwierdzenia pełnego działania na prawdziwym PIRC (sprawdzone tylko połączenie/JOIN)

## Uwagi
- „Przejrzane” nie znaczy „działa”. Liczy się sprawdzenie zachowania.
- Pliki testów zostały usunięte na życzenie. Brak testów = brak automatycznego sprawdzania po zmianach.
