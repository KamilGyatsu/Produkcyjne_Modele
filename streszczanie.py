"""
Projekt 6: Co jest w tej umowie? Streszczanie dokumentów.

Streszcza polskie dokumenty prawne lokalnym modelem w Ollamie lub LM Studio.
  Metoda 1 – cały tekst naraz (W. Głowiński)
  Metoda 2 – fragmenty + łączenie (K. Brzóska)

Użycie:
  python streszczanie.py --dokument dokumenty/umowa_najmu.txt --metoda 1
  python streszczanie.py --dokument dokumenty/umowa_najmu.txt --metoda 2 --wersja korekta1 --max-znakow 9000 --wyjscie streszczenia_korekta1
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# --- Ustawienia domyślne -----------------------------------------------------

OLLAMA_URL = "http://localhost:11434/api/chat"
LMSTUDIO_URL = "http://localhost:1234/v1/chat/completions"
BACKEND = "ollama"             # "ollama" albo "lmstudio" (zmieniane flagą --backend)
MODEL = "qwen2.5:7b"
NUM_CTX = 24576                # jawnie; 16384 nie mieści regulaminu (~17,5 tys. tokenów) w metodzie 1
TEMPERATURE = 0                # powtarzalne wyniki, mniej halucynacji
REZERWA_NA_ODPOWIEDZ = 1500    # tokeny, które muszą zostać wolne na streszczenie
MAX_TOKENOW_ODPOWIEDZI = 1500  # limit długości odpowiedzi – chroni przed zapętleniem modelu
KARA_ZA_POWTORZENIA = 1.1      # repeat_penalty: zniechęca model do powtarzania tych samych zdań
MAX_ZNAKOW_FRAGMENT = 4500     # domyślna długość fragmentu (zmieniana flagą --max-znakow)

PROMPT_SYSTEMOWY = (
    "Jesteś asystentem, który streszcza polskie dokumenty prawne. "
    "Piszesz wyłącznie po polsku. "
    "Opierasz się WYŁĄCZNIE na treści dokumentu podanego przez użytkownika. "
    "Nie dodajesz żadnych informacji, ocen ani porad spoza tekstu. "
    "Kwoty, procenty, terminy, liczby dni i numery paragrafów przepisujesz "
    "dokładnie tak, jak są w dokumencie. Jeśli czegoś nie ma w tekście, nie piszesz o tym. "
    "Każdy temat opisujesz tylko raz i nie przepisujesz pustych pól wzoru."
)

# --- Warianty promptów (baza, korekta1, korekta2) ----------------------------

PROMPTY = {
    "baza": {
        "system": PROMPT_SYSTEMOWY,
        "metoda_1": """Poniżej znajduje się pełna treść dokumentu prawnego.

Napisz jego streszczenie w formie listy punktowanej (10–15 punktów).
Każdy punkt to jeden najważniejszy zapis dokumentu: kto, co musi lub czego nie może,
w jakim terminie, za ile, pod jaką sankcją. Na końcu punktu podaj w nawiasie paragraf, np. (§ 5 ust. 3).

Uwzględnij w szczególności:
- strony i przedmiot umowy,
- opłaty, terminy płatności i zabezpieczenia,
- obowiązki i zakazy,
- warunki rozwiązania lub wypowiedzenia,
- kary i odpowiedzialność.

DOKUMENT:
\"\"\"
{tekst}
\"\"\"

STRESZCZENIE:""",
        "fragment": """Poniżej znajduje się fragment dokumentu prawnego.

Wypisz w punktach najważniejsze postanowienia z TEGO FRAGMENTU (strony, przedmiot,
opłaty, terminy, zabezpieczenia, obowiązki, zakazy, wypowiedzenie/rozwiązanie,
kary i odpowiedzialność). Na końcu każdego punktu podaj w nawiasie paragraf lub
jednostkę redakcyjną, jeśli występuje we fragmencie, np. (§ 9 ust. 5).
Nie dodawaj żadnych informacji, ocen ani faktów spoza tego fragmentu.

FRAGMENT:
\"\"\"
{fragment}
\"\"\"

NOTATKI Z FRAGMENTU:""",
        "laczenie": """Poniżej znajdują się notatki ze streszczenia kolejnych fragmentów tego samego dokumentu prawnego.

Połącz je w jedno spójne, rzeczowe streszczenie w formie listy punktowanej (10–12 punktów).
Każdy punkt to jeden ważny zapis dokumentu: kto, co musi lub czego nie może,
w jakim terminie, za ile lub pod jaką sankcją, z podaniem numeru paragrafu na końcu.
Zachowaj dokładnie wszystkie terminy, liczby, kwoty, procenty, proporcje i numery paragrafów (§).
Nie powielaj tych samych punktów i nie dodawaj niczego spoza poniższego materiału.

MATERIAŁ CZĄSTKOWY:
\"\"\"
{streszczenia_czesciowe}
\"\"\"

FINALNE STRESZCZENIE:""",
    },

    "korekta1": {
        "system": (
            PROMPT_SYSTEMOWY
            + " Zawsze precyzyjnie rozróżniaj role stron: kto ma obowiązek, a kto uprawnienie "
            "(nie zamieniaj ról Wynajmującego/Operatora z Najemcą/Abonentem i nie odwracaj sensu zdań)."
        ),
        "metoda_1": """Poniżej znajduje się pełna treść dokumentu prawnego.

Napisz jego streszczenie w formie płaskiej listy numerowanej (10–12 punktów, bez podpunktów).
Każdy punkt ma mieć 1–2 zwięzłe zdania i dokładnie wskazywać: która strona ma obowiązek lub prawo,
jakie są kwoty, procenty, terminy, sankcje oraz numer paragrafu w nawiasie, np. (§ 5 ust. 3).
Nie zamieniaj ról stron i nie dopowiadaj niczego, czego nie ma w tekście.

DOKUMENT:
\"\"\"
{tekst}
\"\"\"

STRESZCZENIE:""",
        "fragment": """Poniżej znajduje się fragment dokumentu prawnego.

Wypisz MAKSYMALNIE 4–5 krótkich, jednozdaniowych punktów (bez podpunktów) z najważniejszymi
faktami z TEGO FRAGMENTU: dokładne nazwy stron/dane, terminy, kwoty, procenty, limity,
sankcje oraz numer paragrafu w nawiasie.
Zawsze dokładnie wskaż, której strony dotyczy obowiązek lub prawo.
Pomijaj ogólne definicje i nie dodawaj żadnych faktów spoza fragmentu.

FRAGMENT:
\"\"\"
{fragment}
\"\"\"

NOTATKI Z FRAGMENTU:""",
        "laczenie": """Poniżej znajdują się zwięzłe notatki z kolejnych fragmentów tego samego dokumentu prawnego.

Połącz je w jedną płaską listę numerowaną (10–12 punktów, po 1–2 zdania każdy, bez podpunktów).
Zadbaj o to, aby uwzględnić zapisy z początku, środka i końca materiału.
Zachowaj dokładnie wszystkie liczby, terminy, kwoty, procenty, proporcje i numery paragrafów (§).
Nie zamieniaj ról stron, nie powielaj tematów i nie dopowiadaj faktów spoza materiału.

MATERIAŁ CZĄSTKOWY:
\"\"\"
{streszczenia_czesciowe}
\"\"\"

FINALNE STRESZCZENIE:""",
    },

    "korekta2": {
        "system": (
            PROMPT_SYSTEMOWY
            + " Zawsze precyzyjnie rozróżniaj role stron (Wynajmujący/Operator vs Najemca/Abonent). "
            "Nie łącz faktów z różnych paragrafów w jedno błędne zdanie i nie dodawaj żadnych ogólnych "
            "sformułowań typu 'zgodnie z przepisami', jeśli nie ma ich wprost w dokumencie."
        ),
        "metoda_1": """Poniżej znajduje się pełna treść dokumentu prawnego.

Napisz jego kompletne streszczenie w formie płaskiej listy numerowanej: DOKŁADNIE 10–12 punktów
(każdy punkt to 1–2 konkretne zdania, bez zagnieżdżonych podpunktów).
Lista MUSI obejmować przekrój CAŁEGO dokumentu – od § 1 aż po ostatni paragraf, w tym (o ile występują w tekście):
1) strony i dokładne dane identyfikacyjne / przedmiot umowy,
2) zawarcie umowy, zakazy, ograniczenia działalności lub podnajmu,
3) adaptacja/nakłady lub zasady korzystania z usług/sprzętu,
4) opłaty, czynsz/rachunki, terminy płatności, obniżki, waloryzacja i odsetki,
5) kaucja, limit kredytowy i inne zabezpieczenia,
6) odpowiedzialność stron, kary umowne, utrata nośników/zwrot przedmiotu,
7) reklamacje, czas obowiązywania, wypowiedzenie, rozwiązanie natychmiastowe, ulgi, akt notarialny (art. 777),
8) zmiany umowy/regulaminu, aktualizacja danych i właściwość sądu.

Na końcu każdego punktu podaj dokładny paragraf w nawiasie, np. (§ 6 ust. 1).
Przepisz wiernie wszystkie liczby, terminy, kwoty i procenty. Nie odwracaj sensu zdań.

DOKUMENT:
\"\"\"
{tekst}
\"\"\"

STRESZCZENIE:""",
        "fragment": """Poniżej znajduje się fragment dokumentu prawnego.

Wypisz MAKSYMALNIE 5 krótkich, jednozdaniowych punktów (bez podpunktów) z najważniejszymi
konkretami z TEGO FRAGMENTU:
- nazwy stron i ich dane rejestrowe/adresowe lub opis przedmiotu umowy,
- zakazy i kluczowe obowiązki ze wskazaniem, której strony dotyczą,
- opłaty, terminy (dni/miesiące), kwoty, procenty, proporcje, kaucje, limity,
- zasady reklamacji, wypowiedzenia, rozwiązania natychmiastowego, zwrotu, kar umownych, aktu notarialnego i zmian umowy.

Na końcu każdego punktu podaj dokładny numer paragrafu i ustępu z tego fragmentu, np. (§ 16 ust. 5).
Nie myl numeru ustępu z numerem paragrafu. Nie dopowiadaj nic spoza tekstu.

FRAGMENT:
\"\"\"
{fragment}
\"\"\"

NOTATKI Z FRAGMENTU:""",
        "laczenie": """Poniżej znajdują się notatki z kolejnych fragmentów (od początku do końca) jednego dokumentu prawnego.

Połącz je w jedną, zwięzłą, płaską listę numerowaną: DOKŁADNIE 10–12 punktów (po 1–2 zdania na punkt, bez podpunktów).
Streszczenie MUSI pokrywać przekrój CAŁEGO dokumentu – nie skupiaj się wyłącznie na pierwszych fragmentach!
Uwzględnij każdy z poniższych obszarów, jeśli pojawia się w notatkach (po 1 punkcie na obszar, bez dublowania):
- strony, dane identyfikacyjne i przedmiot umowy,
- forma zawarcia / odstąpienie / zakazy i ograniczenia (np. podnajem, zakazane działalności),
- adaptacja/nakłady lub obowiązki przy utracie karty/sprzętu,
- opłaty, terminy płatności, waloryzacja, media/podatki lub rachunki i zawieszenie usług,
- kaucja i zabezpieczenia (np. limit kredytowy, akt notarialny),
- odpowiedzialność i kary umowne (dokładnie wskaż, komu przysługuje kara!),
- postępowanie reklamacyjne,
- czas obowiązywania, wypowiedzenie, rozwiązanie natychmiastowe i zwrot ulgi/przedmiotu,
- zmiany regulaminu/umowy, aktualizacja danych i właściwość sądu.

Zachowaj dokładnie wszystkie liczby, kwoty, procenty, terminy i numery paragrafów (§).
Nie odwracaj ról stron i nie dodawaj żadnych informacji spoza notatek.

MATERIAŁ CZĄSTKOWY:
\"\"\"
{streszczenia_czesciowe}
\"\"\"

FINALNE STRESZCZENIE:""",
    },
}


# --- Wspólne funkcje (używane przez obie metody) -----------------------------

def wczytaj_dokument(sciezka: Path) -> str:
    """Wczytuje plik .txt i usuwa puste linie na początku i końcu."""
    tekst = sciezka.read_text(encoding="utf-8").strip()
    if not tekst:
        raise ValueError(f"Plik {sciezka} jest pusty.")
    # Puste pola wzoru ("…………", "......") model przepisuje znak po znaku i wpada w pętlę.
    tekst = re.sub(r"[….]{4,}", "[puste pole]", tekst)
    return tekst


def zapytaj_model(
    prompt: str,
    model: str = MODEL,
    num_ctx: int = NUM_CTX,
    prompt_systemowy: str = PROMPT_SYSTEMOWY,
) -> dict:
    """
    Wysyła jedno zapytanie do Ollamy lub LM Studio i zwraca słownik:
      tekst            – odpowiedź modelu
      tokeny_wejscia   – ile tokenów model faktycznie przeczytał
      tokeny_wyjscia   – ile tokenów wygenerował
      czas_s           – czas zapytania w sekundach
    """
    wiadomosci = [
        {"role": "system", "content": prompt_systemowy},
        {"role": "user", "content": prompt},
    ]
    if BACKEND == "lmstudio":
        url = LMSTUDIO_URL
        zapytanie = {
            "model": model,
            "messages": wiadomosci,
            "temperature": TEMPERATURE,
            "stream": False,
            "max_tokens": MAX_TOKENOW_ODPOWIEDZI,
            "repeat_penalty": KARA_ZA_POWTORZENIA,
        }
    else:
        url = OLLAMA_URL
        zapytanie = {
            "model": model,
            "messages": wiadomosci,
            "stream": False,
            "options": {
                "num_ctx": num_ctx,
                "temperature": TEMPERATURE,
                "num_predict": MAX_TOKENOW_ODPOWIEDZI,
                "repeat_penalty": KARA_ZA_POWTORZENIA,
            },
        }

    dane = json.dumps(zapytanie).encode("utf-8")
    req = urllib.request.Request(
        url, data=dane, headers={"Content-Type": "application/json"}
    )

    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=900) as odp:
            wynik = json.loads(odp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        sys.exit(f"Serwer ({url}) zwrócił błąd {e.code}: {e.read().decode('utf-8', 'replace')}")
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        if BACKEND == "lmstudio":
            wskazowka = ("W LM Studio: zakładka Developer / API modeli lokalnych -> "
                         "załaduj model -> Start Server (port 1234).")
        else:
            wskazowka = (f"Sprawdź, czy działa 'ollama serve' i czy model jest pobrany: "
                         f"ollama pull {model}")
        sys.exit(f"Nie można połączyć się z serwerem ({url}): {e}\n{wskazowka}")
    czas = time.perf_counter() - start

    if "error" in wynik:
        sys.exit(f"Serwer zwrócił błąd: {wynik['error']}")

    if BACKEND == "lmstudio":
        uzycie = wynik.get("usage", {})
        return {
            "tekst": wynik["choices"][0]["message"]["content"].strip(),
            "tokeny_wejscia": uzycie.get("prompt_tokens"),
            "tokeny_wyjscia": uzycie.get("completion_tokens"),
            "czas_s": round(czas, 1),
        }
    return {
        "tekst": wynik["message"]["content"].strip(),
        "tokeny_wejscia": wynik.get("prompt_eval_count"),
        "tokeny_wyjscia": wynik.get("eval_count"),
        "czas_s": round(czas, 1),
    }


def sprawdz_kompletnosc(tokeny_wejscia: int | None, num_ctx: int) -> bool:
    """Sprawdza, czy wejście nie zbliżyło się do limitu okna kontekstowego."""
    if tokeny_wejscia is None:
        print("UWAGA: serwer nie podał liczby tokenów wejścia – nie da się sprawdzić kompletności.")
        return False
    limit = num_ctx - REZERWA_NA_ODPOWIEDZ
    if tokeny_wejscia >= limit:
        print(
            f"UWAGA: wejście ma {tokeny_wejscia} tokenów przy num_ctx={num_ctx}. "
            f"Dokument mógł zostać obcięty – zwiększ --num-ctx."
        )
        return False
    return True


def policz_powtorzenia(tekst: str) -> int:
    """Ile punktów streszczenia powtarza wcześniejsze (porównanie pierwszych 80 liter)."""
    widziane, powtorzenia = set(), 0
    for linia in tekst.splitlines():
        tresc = re.sub(r"[^a-ząćęłńóśźż]", "", linia.lower())[:80]
        if len(tresc) < 20:
            continue
        if tresc in widziane:
            powtorzenia += 1
        widziane.add(tresc)
    return powtorzenia


def statystyki(tekst: str) -> dict:
    """Miary długości streszczenia używane w ocenie."""
    return {"slowa": len(tekst.split()), "znaki": len(tekst)}


# --- Metoda 1: cały tekst naraz ----------------------------------------------

def streszcz_metoda_1(
    tekst: str,
    model: str = MODEL,
    num_ctx: int = NUM_CTX,
    wersja: str = "baza",
) -> dict:
    """Cały dokument w jednym zapytaniu do modelu."""
    p = PROMPTY[wersja]
    odp = zapytaj_model(
        p["metoda_1"].format(tekst=tekst),
        model=model,
        num_ctx=num_ctx,
        prompt_systemowy=p["system"],
    )
    return {
        "metoda": 1,
        "streszczenie": odp["tekst"],
        "liczba_zapytan": 1,
        "tokeny_wejscia": odp["tokeny_wejscia"],
        "tokeny_wyjscia": odp["tokeny_wyjscia"],
        "czas_s": odp["czas_s"],
        "wejscie_kompletne": sprawdz_kompletnosc(odp["tokeny_wejscia"], num_ctx),
    }


# --- Metoda 2: fragmenty + łączenie ------------------------------------------

def podziel_na_fragmenty(tekst: str, max_znakow: int = MAX_ZNAKOW_FRAGMENT) -> list[str]:
    """Dzieli dokument po granicach paragrafów (§ ...), łącząc je do max_znakow."""
    czesci = re.split(r"(?m)(?=^§\s*\d+\b)", tekst.strip())
    czesci = [c.strip() for c in czesci if c.strip()]

    fragmenty: list[str] = []
    biezacy = ""

    for czesc in czesci:
        if len(czesc) > max_znakow:
            if biezacy:
                fragmenty.append(biezacy)
                biezacy = ""
            for i in range(0, len(czesc), max_znakow):
                fragmenty.append(czesc[i : i + max_znakow].strip())
            continue

        kandydat = f"{biezacy}\n\n{czesc}".strip() if biezacy else czesc
        if len(kandydat) <= max_znakow:
            biezacy = kandydat
        else:
            if biezacy:
                fragmenty.append(biezacy)
            biezacy = czesc

    if biezacy:
        fragmenty.append(biezacy)

    return fragmenty


def streszcz_metoda_2(
    tekst: str,
    model: str = MODEL,
    num_ctx: int = NUM_CTX,
    wersja: str = "baza",
    max_znakow: int = MAX_ZNAKOW_FRAGMENT,
) -> dict:
    """Dzieli dokument na fragmenty, streszcza każdy przez zapytaj_model() i łączy jednym zapytaniem."""
    p = PROMPTY[wersja]
    fragmenty = podziel_na_fragmenty(tekst, max_znakow=max_znakow)
    odpowiedzi: list[dict] = []
    notatki: list[str] = []

    for idx, frag in enumerate(fragmenty, start=1):
        odp = zapytaj_model(
            p["fragment"].format(fragment=frag),
            model=model,
            num_ctx=num_ctx,
            prompt_systemowy=p["system"],
        )
        odpowiedzi.append(odp)
        notatki.append(f"[Fragment {idx}/{len(fragmenty)}]\n{odp['tekst']}")

    odp_laczaca = zapytaj_model(
        p["laczenie"].format(streszczenia_czesciowe="\n\n".join(notatki)),
        model=model,
        num_ctx=num_ctx,
        prompt_systemowy=p["system"],
    )
    odpowiedzi.append(odp_laczaca)

    wejscia = [o["tokeny_wejscia"] for o in odpowiedzi if o["tokeny_wejscia"] is not None]
    wyjscia = [o["tokeny_wyjscia"] for o in odpowiedzi if o["tokeny_wyjscia"] is not None]
    kompletnosc = all(
        sprawdz_kompletnosc(o["tokeny_wejscia"], num_ctx) for o in odpowiedzi
    )

    return {
        "metoda": 2,
        "streszczenie": odp_laczaca["tekst"],
        "liczba_zapytan": len(odpowiedzi),
        "tokeny_wejscia": sum(wejscia) if wejscia else None,
        "tokeny_wyjscia": sum(wyjscia) if wyjscia else None,
        "czas_s": round(sum(o["czas_s"] for o in odpowiedzi), 1),
        "wejscie_kompletne": kompletnosc,
        "max_znakow_fragment": max_znakow,
    }


# --- Uruchomienie z linii poleceń --------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Streszczanie dokumentów prawnych.")
    parser.add_argument("--dokument", required=True, type=Path, help="ścieżka do pliku .txt")
    parser.add_argument("--metoda", required=True, type=int, choices=[1, 2])
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--num-ctx", default=NUM_CTX, type=int,
                        help="Ollama: ustawiane w zapytaniu; LM Studio: wpisz tę samą wartość "
                             "co 'Context Length' przy ładowaniu modelu")
    parser.add_argument("--backend", default="ollama", choices=["ollama", "lmstudio"])
    parser.add_argument("--wersja", default="baza", choices=list(PROMPTY.keys()),
                        help="wersja promptów: baza, korekta1, korekta2")
    parser.add_argument("--max-znakow", default=MAX_ZNAKOW_FRAGMENT, type=int,
                        help="maks. liczba znaków na fragment w metodzie 2")
    parser.add_argument("--wyjscie", default=Path("streszczenia"), type=Path,
                        help="folder na wyniki (domyślnie: streszczenia/)")
    args = parser.parse_args()

    global BACKEND
    BACKEND = args.backend

    tekst = wczytaj_dokument(args.dokument)
    print(f"Dokument: {args.dokument} ({statystyki(tekst)['slowa']} słów)")
    print(
        f"Metoda {args.metoda}, {BACKEND}, model {args.model}, "
        f"num_ctx={args.num_ctx}, wersja={args.wersja}"
        + (f", max_znakow={args.max_znakow}" if args.metoda == 2 else "")
        + " ..."
    )

    if args.metoda == 1:
        wynik = streszcz_metoda_1(tekst, model=args.model, num_ctx=args.num_ctx, wersja=args.wersja)
    else:
        wynik = streszcz_metoda_2(
            tekst,
            model=args.model,
            num_ctx=args.num_ctx,
            wersja=args.wersja,
            max_znakow=args.max_znakow,
        )

    wynik.update(
        dokument=args.dokument.name,
        backend=BACKEND,
        model=args.model,
        num_ctx=args.num_ctx,
        temperature=TEMPERATURE,
        wersja_promptu=args.wersja,
        **statystyki(wynik["streszczenie"]),
        powtorzone_punkty=policz_powtorzenia(wynik["streszczenie"]),
    )

    args.wyjscie.mkdir(parents=True, exist_ok=True)
    nazwa = f"{args.dokument.stem}_metoda{args.metoda}"
    (args.wyjscie / f"{nazwa}.txt").write_text(wynik["streszczenie"], encoding="utf-8")
    (args.wyjscie / f"{nazwa}.json").write_text(
        json.dumps(wynik, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\n" + wynik["streszczenie"] + "\n")
    print(
        f"Słowa: {wynik['slowa']}, znaki: {wynik['znaki']}, "
        f"tokeny wejścia: {wynik['tokeny_wejscia']}, czas: {wynik['czas_s']} s"
    )
    print(f"Zapisano: {args.wyjscie / nazwa}.txt / .json")
    if not wynik["wejscie_kompletne"]:
        print("UWAGA: wejście mogło zostać obcięte – ten wynik nie nadaje się do oceny.")
    if wynik["powtorzone_punkty"]:
        print(f"UWAGA: {wynik['powtorzone_punkty']} punktów to powtórzenia – model się zapętlił.")
    if wynik["metoda"] == 1 and (wynik["tokeny_wyjscia"] or 0) >= MAX_TOKENOW_ODPOWIEDZI:
        print("UWAGA: odpowiedź osiągnęła limit długości i jest ucięta.")


if __name__ == "__main__":
    main()