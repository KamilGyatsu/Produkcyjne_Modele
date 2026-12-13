"""
Ocena streszczeń według miar z harmonogramu (zadania 4 i 5).

Łączy:
  - wzorzec.json                – lista kluczowych zapisów dla każdego dokumentu,
  - ocena_reczna_N.json         – ręczna ocena: które zapisy znaleziono i które zdania są niezgodne,
  - streszczenia/*.json         – streszczenia i ich statystyki z streszczanie.py,
i zapisuje tabelę wyników do pliku CSV.

Użycie:
  python ocena.py                                   # ocena_reczna_1.json -> wyniki_1.csv
  python ocena.py --ocena ocena_reczna_2.json --wyjscie wyniki_2.csv
  python ocena.py --podpowiedz                      # pomoc przy ręcznej ocenie
"""

import argparse
import csv
import json
import re
from pathlib import Path

PROG_POKRYCIA = 0.8  # cel z harmonogramu: co najmniej 80% zapisów


def wczytaj_json(sciezka: Path):
    return json.loads(sciezka.read_text(encoding="utf-8"))


def wzorzec_po_dokumencie(wzorzec: list) -> dict:
    return {d["dokument"]: d for d in wzorzec}


def policz_powtorzenia(tekst: str) -> int:
    """Ile punktów powtarza wcześniejsze (porównanie pierwszych 80 liter)."""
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


def policz_punkty(tekst: str) -> int:
    """Liczba punktów głównego poziomu listy (bez wcięć)."""
    return sum(1 for l in tekst.splitlines() if re.match(r"^(?:[-*•]|\d+[.)])\s", l))


def wiersz_wyniku(ocena: dict, wzorzec: dict) -> dict:
    dok = wzorzec[ocena["dokument"]]
    ids_wzorca = [z["id"] for z in dok["zapisy"]]
    nieznane = set(ocena["znalezione"]) - set(ids_wzorca)
    if nieznane:
        raise ValueError(f"{ocena['dokument']}: id spoza wzorca: {sorted(nieznane)}")

    s = wczytaj_json(Path(ocena["streszczenie"]))
    tekst = s["streszczenie"]
    znalezione = [i for i in ids_wzorca if i in ocena["znalezione"]]
    pokrycie = len(znalezione) / len(ids_wzorca)
    niezgodnosci = len(ocena["niezgodnosci"])

    return {
        "dokument": ocena["dokument"],
        "metoda": ocena["metoda"],
        "model": s.get("model"),
        "backend": s.get("backend"),
        "num_ctx": s.get("num_ctx"),
        "znalezione_zapisy": len(znalezione),
        "zapisy_we_wzorcu": len(ids_wzorca),
        "pokrycie_proc": round(100 * pokrycie, 1),
        "brakujace": " ".join(i for i in ids_wzorca if i not in ocena["znalezione"]),
        "niezgodnosci": niezgodnosci,
        "slowa": len(tekst.split()),
        "znaki": len(tekst),
        "punkty": policz_punkty(tekst),
        "powtorzone_punkty": policz_powtorzenia(tekst),
        "liczba_zapytan": s.get("liczba_zapytan"),
        "tokeny_wejscia": s.get("tokeny_wejscia"),
        "tokeny_wyjscia": s.get("tokeny_wyjscia"),
        "czas_s": s.get("czas_s"),
        "wejscie_kompletne": s.get("wejscie_kompletne"),
        "cel_spelniony": pokrycie >= PROG_POKRYCIA and niezgodnosci == 0,
    }


def podpowiedz(wzorzec: dict, katalog: Path) -> None:
    """
    Dla każdego streszczenia i zapisu pokazuje, które kluczowe fakty występują w tekście
    (porównanie po początkach słów, więc odmiana nie przeszkadza). To tylko podpowiedź –
    decyzję o znalezieniu zapisu podejmuje człowiek.
    """
    def rdzenie(fraza: str) -> list[str]:
        return [w[:5] for w in re.findall(r"\w+", fraza.lower()) if len(w) >= 3]

    for plik in sorted(katalog.glob("*.json")):
        s = wczytaj_json(plik)
        tekst = s["streszczenie"].lower()
        dok = next((d for k, d in wzorzec.items()
                    if (k.split("_")[0] in plik.stem.lower())), None)
        if dok is None:
            continue
        print(f"\n=== {plik.name}")
        for z in dok["zapisy"]:
            trafione = [f for f in z["kluczowe_fakty"] if all(r in tekst for r in rdzenie(f))]
            print(f"  {z['id']:4} {len(trafione)}/{len(z['kluczowe_fakty'])}  {z['tytul']}"
                  + (f"  → {', '.join(trafione)}" if trafione else ""))


def main() -> None:
    parser = argparse.ArgumentParser(description="Ocena streszczeń według listy wzorcowej.")
    parser.add_argument("--wzorzec", default=Path("wzorzec.json"), type=Path)
    parser.add_argument("--ocena", default=Path("ocena_reczna_1.json"), type=Path)
    parser.add_argument("--wyjscie", default=Path("wyniki_1.csv"), type=Path)
    parser.add_argument("--podpowiedz", action="store_true",
                        help="pokaż automatyczne trafienia kluczowych faktów w streszczeniach")
    parser.add_argument("--streszczenia", default=Path("streszczenia"), type=Path)
    args = parser.parse_args()

    wzorzec = wzorzec_po_dokumencie(wczytaj_json(args.wzorzec))

    if args.podpowiedz:
        podpowiedz(wzorzec, args.streszczenia)
        return

    oceny = wczytaj_json(args.ocena)["oceny"]
    wiersze = [wiersz_wyniku(o, wzorzec) for o in oceny]

    with args.wyjscie.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(wiersze[0]), delimiter=";")
        w.writeheader()
        w.writerows(wiersze)

    print(f"{'dokument':38} {'m':>2} {'pokrycie':>9} {'niezg.':>6} {'słowa':>6} {'powt.':>5}  cel")
    for r in wiersze:
        print(f"{r['dokument']:38} {r['metoda']:>2} {r['pokrycie_proc']:>8}% "
              f"{r['niezgodnosci']:>6} {r['slowa']:>6} {r['powtorzone_punkty']:>5}  "
              f"{'TAK' if r['cel_spelniony'] else 'nie'}"
              + ("" if r["wejscie_kompletne"] else "  (wejście obcięte!)"))
    print(f"\nZapisano: {args.wyjscie}")


if __name__ == "__main__":
    main()