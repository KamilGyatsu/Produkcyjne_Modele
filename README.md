# Projekt 6: Co jest w tej umowie? Streszczanie dokumentów

Program w Pythonie, który streszcza polskie dokumenty prawne lokalnym modelem językowym uruchomionym w [Ollamie](https://ollama.com). Porównujemy w nim dwie metody streszczania:

- **Metoda 1, cały tekst naraz:** model dostaje cały dokument w jednym zapytaniu.
- **Metoda 2, fragmenty i łączenie:** dokument jest dzielony na fragmenty, każdy fragment jest streszczany osobno, a częściowe streszczenia łączy się w jedno końcowe.

**Cel:** każda metoda ma odnaleźć co najmniej **80% kluczowych zapisów** z listy wzorcowej i nie może dodać **ani jednego zdania niezgodnego** z treścią dokumentu.

| | |
|---|---|
| **Zespół** | Wiktor Głowiński (104526), Kamil Brzóska (104513) |
| **Grupa** | Grupa laboratoryjna 5 |
| **Termin** | 04.01.2027 |

---

## Dokumenty testowe

| Plik | Opis |
|---|---|
| `dokumenty/umowa_najmu.txt` | Wzór umowy najmu lokalu użytkowego (Gmina Miasto Zakopane) |
| `dokumenty/regulamin_uslug.txt` | Regulamin świadczenia usług telekomunikacyjnych P4 Sp. z o.o. |

Oba dokumenty są ogólnodostępne, napisane po polsku i mają 5–10 stron. Teksty zostały oczyszczone z nagłówków stron, numeracji i błędów podziału wierszy.

## Zakres

**Projekt obejmuje:**
- przetwarzanie 2 polskojęzycznych dokumentów tekstowych,
- implementację obu metod streszczania w Ollamie,
- ilościowe i jakościowe porównanie uzyskanych streszczeń.

**Projekt nie obejmuje:**
- rozpoznawania tekstu ze skanów (OCR),
- interfejsu graficznego,
- oceny, czy zapisy są poprawne prawnie.

---

## Struktura repozytorium

```
.
├── dokumenty/            # dokumenty wejściowe (.txt)
├── wzorzec.json          # uzgodniona lista kluczowych zapisów dla każdego dokumentu
├── streszczanie.py       # implementacja metody 1 i metody 2
├── streszczenia/        # wygenerowane streszczenia (.txt) i ich statystyki (.json)
├── ocena.py              # liczy miary i zapisuje wyniki_N.csv
├── ocena_reczna_1.json   # ręczna ocena streszczeń bazowych (znalezione zapisy, niezgodności)
├── wyniki_1.csv          # ocena streszczeń bazowych
├── wyniki_2.csv          # ocena po korektach promptów i długości fragmentów
├── raport.pdf            # raport końcowy z porównaniem metod
└── README.md
```

## Wymagania

- Python 3.10 lub nowszy
- zainstalowana i uruchomiona [Ollama](https://ollama.com/download)
- model językowy, domyślnie `qwen2.5:7b`
- około 8 GB RAM dla modelu 7B

## Instalacja

```bash
git clone <adres-repozytorium>
cd <nazwa-repozytorium>

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

ollama pull qwen2.5:7b
```

## Uruchomienie

Ollama musi działać w tle (`ollama serve` albo aplikacja Ollama). Potem:

```bash
# metoda 1: cały tekst naraz
python streszczanie.py --dokument dokumenty/umowa_najmu.txt --metoda 1

# metoda 2: fragmenty + łączenie
python streszczanie.py --dokument dokumenty/umowa_najmu.txt --metoda 2
```

> Nazwy argumentów trzeba dopasować do ostatecznej wersji `streszczanie.py`.

## Ustawienia modelu

| Parametr | Wartość | Dlaczego |
|---|---|---|
| `model` | `qwen2.5:7b` | dobrze radzi sobie z językiem polskim i działa lokalnie |
| `num_ctx` | `24576` | domyślny kontekst obciąłby dokument; 16384 nie mieścił regulaminu (~17,5 tys. tokenów) |
| `num_predict` / `max_tokens` | `1500` | limit długości odpowiedzi, żeby zapętlony model nie zapełnił całego kontekstu |
| `repeat_penalty` | `1.1` | zniechęca model do powtarzania tych samych punktów |
| `temperature` | `0` | powtarzalne wyniki i mniej dopowiadania faktów |

Prompt wprost zabrania modelowi dodawania informacji spoza dokumentu oraz zmieniania kwot i terminów.

---

## Sposób oceny

1. **Lista wzorcowa (`wzorzec.json`):** każdy członek zespołu osobno spisał 8–10 najważniejszych zapisów dla każdego dokumentu. Potem uzgodniliśmy wspólną listę. Każdy zapis ma numer paragrafu, opis i listę kluczowych faktów, czyli kwot, terminów i limitów.
2. **Miary:**
   - **pokrycie:** odsetek zapisów z listy wzorcowej, które znalazły się w streszczeniu (cel ≥ 80%),
   - **niezgodności:** liczba zdań sprzecznych z oryginałem albo z niego niewynikających (cel: 0),
   - **długość:** liczba słów i znaków w końcowym streszczeniu.
3. **Dwie rundy:** najpierw streszczenia bazowe (`wyniki_1.csv`), potem dwie korekty promptów i długości fragmentów (`wyniki_2.csv`).

```bash
python ocena.py --podpowiedz   # które kluczowe fakty występują w streszczeniach (pomoc przy ocenie)
python ocena.py                # ocena_reczna_1.json -> wyniki_1.csv
python ocena.py --ocena ocena_reczna_2.json --wyjscie wyniki_2.csv
```

Decyzję, czy zapis został znaleziony i czy zdanie jest niezgodne z dokumentem, podejmuje człowiek i wpisuje ją do `ocena_reczna_N.json`. Skrypt liczy z tego pokrycie, niezgodności, długość i powtórzenia.

## Wyniki

_Uzupełnić po zadaniu 4 i 5._

| Dokument | Metoda | Pokrycie | Niezgodności | Słowa | Znaki |
|---|---|---|---|---|---|
| Umowa najmu | 1 | – | – | – | – |
| Umowa najmu | 2 | – | – | – | – |
| Regulamin | 1 | – | – | – | – |
| Regulamin | 2 | – | – | – | – |

Wnioski i uzasadnienie wyboru lepszej metody są w pliku `raport.pdf`.

---

## Harmonogram

| Nr | Zadanie | Osoba | Termin | Efekt |
|---|---|---|---|---|
| 1 | Pozyskanie i oczyszczenie dokumentów | K. Brzóska | 06.12.2026 | `dokumenty/` |
| 2 | Lista kluczowych zapisów i uzgodnienie wzorca | W. Głowiński, K. Brzóska | 10.12.2026 | `wzorzec.json` |
| 3 | Implementacja metody 1 i 2 | W. Głowiński (m. 1), K. Brzóska (m. 2) | 17.12.2026 | `streszczanie.py` |
| 4 | Streszczenia bazowe i ocena | W. Głowiński | 21.12.2026 | `wyniki_1.csv` |
| 5 | Korekty promptów i fragmentów, ponowna ocena | K. Brzóska | 28.12.2026 | `wyniki_2.csv` |
| 6 | Raport końcowy | W. Głowiński | 02.01.2027 | `raport.pdf` |
| 7 | Porządki w kodzie, README, archiwum | K. Brzóska | 04.01.2027 | `projekt_6.zip` |

## Ryzyka

| Ryzyko | Jak mu zapobiegamy |
|---|---|
| Ollama obetnie koniec długiego dokumentu | ustawiamy wprost `num_ctx = 24576` i sprawdzamy, czy model dostał cały tekst |
| Model doda nieistniejące fakty albo zmieni kwoty i terminy | `temperature = 0`, prompt z zakazem dopowiadania, wybór odpowiedniego modelu |
| Któraś osoba nie zdąży przed terminem | wspólne repozytorium i ten README, dzięki którym druga osoba może przejąć zadanie |