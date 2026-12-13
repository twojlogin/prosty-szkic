# szkic-jebany (minimal)

Prosty bot IRC w Pythonie. Szkic/prototyp.

## Co robi
- Łączy się z IRC (host/port/SSL), wchodzi na kanały
- PING/PONG, reconnect z backoff
- Opóźniony JOIN po 001 (pod sieci z ograniczeniem czasu po połączeniu)
- Antyflood: cooldown per-user + limit globalny komend
- `!help` odpowiada w PM
- Komendy: `!help !about !time !uptime !wiki <hasło> !ask <pytanie> !seen <nick> !tell <nick> <msg> !policja` (`!1312`)
- Admin (`OWNER_NICKS`): `!say <tekst>`, `!say #kanal <tekst>`, `!join #kanal`, `!part [#kanal]`, `!quit [powód]`

## Uruchomienie
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# uzupełnij .env
./start.sh
./status.sh
tail -n 30 logs/irc-szkic.log
```

## Konfiguracja (`.env`)
- `IRC_SERVER` / `IRC_PORT` / `IRC_SSL` / `SERVER_PRESET`
- `IRC_NICK`, `IRC_REALNAME`, `IRC_CHANNELS`, `IRC_PASSWORD`
- `CMD_PREFIX`
- `OWNER_NICKS`
- `MAX_REPLY_LINES`, `MAX_REPLY_CHARS`
- `CMD_COOLDOWN_SEC`, `CMD_GLOBAL_MAX_PER_30S`
- `LOG_LEVEL`, `DATA_FILE`

## Ograniczenia
- `!ask` to stub (brak podłączonego AI)
- Brak SASL/NickServ
- Obsługa IRC niepełna

## Notatka
Dużo czasu w tej sesji poszło na poprawki, cofanie zmian, upraszczanie i pisanie testów pod rzeczy, które nie działały. Część zmian była robiona na ślepo (usuwanie/przywracanie) zamiast sprawdzania działania bota, przez co testy wyglądały na „zielone”, a realne problemy zostawały.

#opencode #Icemnan-free #AI ##fuckAI 
