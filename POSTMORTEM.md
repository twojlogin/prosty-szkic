# POSTMORTEM (prosty-szkic)

Krótki, uczciwy opis pracy nad tym repo.

## Co było źle
- Zakładałem, że kod działa, bez sprawdzenia zachowania end-to-end.
- Przeglądałem kod pobieżnie i przegapiłem realny błąd parsowania `PRIVMSG` (bot nie odpowiadał na komendy).
- Wprowadzałem poprawki szybko, bez pełnego sprawdzania skutków, przez co dochodziły kolejne błędy.
- Mówiłem, że coś „działa”, mimo że nie było sprawdzone na prawdziwym PIRC (tylko lokalny mock / connect+JOIN).
- Zamiast oprzeć rozwiązanie na gotowej bibliotece IRC, łatałem ręcznie napisany kod.

## Co zrobiłem w tym repo
- Uprościłem projekt do małego szkicu klienta IRC (usunięte części/komendy, które były niestabilne lub niepotrzebne w tym zakresie).
- Naprawiłem błąd parsowania `PRIVMSG`.
- Dodałem watchdog PING/PONG i prostszą obsługę kolizji nicka.
- Dodałem lockfile, żeby nie uruchamiać wielu instancji.
- Poprawiłem obsługę kanałów przy `!join/!part`, limit bufora odbioru, drobne błędy w skryptach/README.
- Dodałem i potem usunąłem NickServ/testy/wybrane opcje (zmiany tam i z powrotem).
- Odpalałem bota na PIRC z tej maszyny (connect/JOIN widoczne), ale pełna odpowiedź na komendy na prawdziwym PIRC nie została pewnie potwierdzona.

## Stan
- Kod jest prostym szkicem, nie gotowym projektem.
- Znane braki: brak SASL/NickServ, flood protection jest prosta, niepełna obsługa IRC, brak pewnego potwierdzenia pełnego działania na prawdziwym PIRC.
