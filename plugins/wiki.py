import re
import requests
from urllib.parse import quote


def _shorten(text: str, max_sentences: int = 2, max_chars: int = 350) -> str:
    text = " ".join((text or "").strip().split())
    if not text:
        return ""
    # proste cięcie na zdania
    parts = re.split(r'(?<=[.!?])\s+', text)
    out = " ".join(parts[:max_sentences]).strip()
    if len(out) > max_chars:
        out = out[: max_chars - 3].rstrip() + "..."
    return out


def _fetch_summary(lang: str, term: str) -> str | None:
    url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{quote(term.replace(' ', '_'))}"
    headers = {"User-Agent": "CzadBot/1.0 (IRC bot; kontakt: lokalny)"}
    r = requests.get(url, timeout=8, headers=headers)
    if r.status_code != 200:
        return None
    data = r.json()
    # brak strony / dysambiguacja
    if data.get("type") == "disambiguation":
        extract = data.get("extract") or "Hasło jest niejednoznaczne."
        return _shorten(extract, 2)
    extract = (data.get("extract") or "").strip()
    if not extract:
        return None
    return _shorten(extract, 2)


def cmd_wiki(arg: str) -> str:
    term = (arg or "").strip()
    if not term:
        return "Użycie: !wiki <hasło> (np. !wiki Linuks)"
    try:
        # najpierw PL, potem EN
        for lang in ("pl", "en"):
            summary = _fetch_summary(lang, term)
            if summary:
                prefix = "Wiki" if lang == "pl" else "Wiki(EN)"
                return f"{prefix}: {summary}"
        return f"Nie znalazłem hasła na Wikipedii: {term}"
    except Exception:
        return f"Błąd pobierania Wikipedii dla: {term}"
