"""
Projekt 6: Co jest w tej umowie? Streszczanie dokumentów.

Streszcza polskie dokumenty prawne lokalnym modelem w Ollamie.
  Metoda 1 – cały tekst naraz (W. Głowiński)
  Metoda 2 – fragmenty + łączenie (K. Brzóska)

Użycie:
  python streszczanie.py --dokument dokumenty/umowa_najmu.txt --metoda 1
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# --- Ustawienia domyślne -----------------------------------------------------

OLLAMA_URL = "http://localhost:11434/api/chat"
LMSTUDIO_URL = "http://localhost:1234/v1/chat/completions"
BACKEND = "ollama"       # "ollama" albo "lmstudio" (zmieniane flagą --backend)
MODEL = "qwen2.5:7b"
NUM_CTX = 24576          # jawnie; 16384 nie mieści regulaminu (~17,5 tys. tokenów) w metodzie 1
TEMPERATURE = 0          # powtarzalne wyniki, mniej halucynacji
REZERWA_NA_ODPOWIEDZ = 1500  # tokeny, które muszą zostać wolne na streszczenie
MAX_TOKENOW_ODPOWIEDZI = 1500  # limit długości odpowiedzi – chroni przed zapętleniem modelu
KARA_ZA_POWTORZENIA = 1.1      # repeat_penalty: zniechęca model do powtarzania tych samych zdań

PROMPT_SYSTEMOWY = (
    "Jesteś asystentem, który streszcza polskie dokumenty prawne. "
    "Piszesz wyłącznie po polsku. "
    "Opierasz się WYŁĄCZNIE na treści dokumentu podanego przez użytkownika. "
    "Nie dodajesz żadnych informacji, ocen ani porad spoza tekstu. "
    "Kwoty, procenty, terminy, liczby dni i numery paragrafów przepisujesz "
    "dokładnie tak, jak są w dokumencie. Jeśli czegoś nie ma w tekście, nie piszesz o tym. "
    "Każdy temat opisujesz tylko raz i nie przepisujesz pustych pól wzoru."
)

PROMPT_METODA_1 = """Poniżej znajduje się pełna treść dokumentu prawnego.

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

STRESZCZENIE:"""


# --- Wspólne funkcje (używane przez obie metody) -----------------------------

def wczytaj_dokument(sciezka: Path) -> str:
    """Wczytuje plik .txt i usuwa puste linie na początku i końcu."""
    tekst = sciezka.read_text(encoding="utf-8").strip()
    if not tekst:
        raise ValueError(f"Plik {sciezka} jest pusty.")
    # Puste pola wzoru ("…………", "......") model przepisuje znak po znaku i wpada w pętlę.
    tekst = re.sub(r"[….]{4,}", "[puste pole]", tekst)
    return tekst


def zapytaj_model(prompt: str, model: str = MODEL, num_ctx: int = NUM_CTX) -> dict:
    """
    Wysyła jedno zapytanie do Ollamy i zwraca słownik:
      tekst            – odpowiedź modelu
      tokeny_wejscia   – ile tokenów model faktycznie przeczytał (prompt_eval_count)
      tokeny_wyjscia   – ile tokenów wygenerował (eval_count)
      czas_s           – czas zapytania w sekundach
    """
    wiadomosci = [
        {"role": "system", "content": PROMPT_SYSTEMOWY},
        {"role": "user", "content": prompt},
    ]
    if BACKEND == "lmstudio":
        # LM Studio: długość kontekstu ustawia się przy ładowaniu modelu w aplikacji
        url = LMSTUDIO_URL
        zapytanie = {"model": model, "messages": wiadomosci,
                     "temperature": TEMPERATURE, "stream": False,
                     "max_tokens": MAX_TOKENOW_ODPOWIEDZI,
                     "repeat_penalty": KARA_ZA_POWTORZENIA}
    else:
        url = OLLAMA_URL
        zapytanie = {"model": model, "messages": wiadomosci, "stream": False,
                     "options": {"num_ctx": num_ctx, "temperature": TEMPERATURE,
                                 "num_predict": MAX_TOKENOW_ODPOWIEDZI,
                                 "repeat_penalty": KARA_ZA_POWTORZENIA}}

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
            wskazowka = ("W LM Studio: zakładka Developer -> załaduj model -> Start Server "
                         "(port 1234).")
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
    """
    Ollama nie zgłasza błędu przy przepełnieniu kontekstu, tylko po cichu obcina tekst.
    Jeśli model przeczytał prawie cały kontekst, uznajemy, że wejście mogło być ucięte.
    """
    if tokeny_wejscia is None:
        print("UWAGA: Ollama nie podała liczby tokenów wejścia – nie da się sprawdzić kompletności.")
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
        # porównujemy tylko litery z początku punktu, żeby złapać też prawie identyczne punkty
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

def streszcz_metoda_1(tekst: str, model: str = MODEL, num_ctx: int = NUM_CTX) -> dict:
    """Cały dokument w jednym zapytaniu do modelu."""
    odp = zapytaj_model(PROMPT_METODA_1.format(tekst=tekst), model=model, num_ctx=num_ctx)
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

import re

MAX_ZNAKOW_FRAGMENT = 4500

PROMPT_FRAGMENT = """Poniżej znajduje się fragment dokumentu prawnego.

Wypisz w punktach najważniejsze postanowienia z TEGO FRAGMENTU (strony, przedmiot,
opłaty, terminy, zabezpieczenia, obowiązki, zakazy, wypowiedzenie/rozwiązanie,
kary i odpowiedzialność). Na końcu każdego punktu podaj w nawiasie paragraf lub
jednostkę redakcyjną, jeśli występuje we fragmencie, np. (§ 9 ust. 5).
Nie dodawaj żadnych informacji, ocen ani faktów spoza tego fragmentu.

FRAGMENT:
\"\"\"
{fragment}
\"\"\"

NOTATKI Z FRAGMENTU:"""

PROMPT_LACZENIE = """Poniżej znajdują się notatki ze streszczenia kolejnych fragmentów tego samego dokumentu prawnego.

Połącz je w jedno spójne, rzeczowe streszczenie w formie listy punktowanej (10–12 punktów).
Każdy punkt to jeden ważny zapis dokumentu: kto, co musi lub czego nie może,
w jakim terminie, za ile lub pod jaką sankcją, z podaniem numeru paragrafu na końcu.
Zachowaj dokładnie wszystkie terminy, liczby, kwoty, procenty, proporcje i numery paragrafów (§).
Nie powielaj tych samych punktów i nie dodawaj niczego spoza poniższego materiału.

MATERIAŁ CZĄSTKOWY:
\"\"\"
{streszczenia_czesciowe}
\"\"\"

FINALNE STRESZCZENIE:"""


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


def streszcz_metoda_2(tekst: str, model: str = MODEL, num_ctx: int = NUM_CTX) -> dict:
    """Dzieli dokument na fragmenty, streszcza każdy przez zapytaj_model() i łączy jednym zapytaniem."""
    fragmenty = podziel_na_fragmenty(tekst)
    odpowiedzi: list[dict] = []
    notatki: list[str] = []

    for idx, frag in enumerate(fragmenty, start=1):
        odp = zapytaj_model(
            PROMPT_FRAGMENT.format(fragment=frag),
            model=model,
            num_ctx=num_ctx,
        )
        odpowiedzi.append(odp)
        notatki.append(f"[Fragment {idx}/{len(fragmenty)}]\n{odp['tekst']}")

    odp_laczaca = zapytaj_model(
        PROMPT_LACZENIE.format(streszczenia_czesciowe="\n\n".join(notatki)),
        model=model,
        num_ctx=num_ctx,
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
    }


# --- Uruchomienie z linii poleceń --------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Streszczanie dokumentów prawnych w Ollamie.")
    parser.add_argument("--dokument", required=True, type=Path, help="ścieżka do pliku .txt")
    parser.add_argument("--metoda", required=True, type=int, choices=[1, 2])
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--num-ctx", default=NUM_CTX, type=int,
                        help="Ollama: ustawiane w zapytaniu; LM Studio: wpisz tę samą wartość "
                             "co 'Context Length' przy ładowaniu modelu")
    parser.add_argument("--backend", default="ollama", choices=["ollama", "lmstudio"])
    parser.add_argument("--wyjscie", default=Path("streszczenia"), type=Path,
                        help="folder na wyniki (domyślnie: streszczenia/)")
    args = parser.parse_args()

    global BACKEND
    BACKEND = args.backend

    tekst = wczytaj_dokument(args.dokument)
    print(f"Dokument: {args.dokument} ({statystyki(tekst)['slowa']} słów)")
    print(f"Metoda {args.metoda}, {BACKEND}, model {args.model}, num_ctx={args.num_ctx} ...")

    metoda = streszcz_metoda_1 if args.metoda == 1 else streszcz_metoda_2
    wynik = metoda(tekst, model=args.model, num_ctx=args.num_ctx)
    wynik.update(
        dokument=args.dokument.name,
        backend=BACKEND,
        model=args.model,
        num_ctx=args.num_ctx,
        temperature=TEMPERATURE,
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