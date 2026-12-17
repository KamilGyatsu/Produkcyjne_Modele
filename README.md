# Projekt 6: Co jest w tej umowie? Streszczanie dokumentów

Program w Pythonie, który streszcza polskie dokumenty prawne lokalnym modelem językowym. Porównuje dwie metody streszczania:

- **Metoda 1, cały tekst naraz:** model dostaje cały dokument w jednym zapytaniu.
- **Metoda 2, fragmenty i łączenie:** dokument jest dzielony na fragmenty po granicach paragrafów (§), każdy fragment jest streszczany osobno, a notatki łączy jedno końcowe zapytanie.

**Cel:** odnaleźć co najmniej **80% kluczowych zapisów** z listy wzorcowej i nie dodać **ani jednego zdania niezgodnego** z treścią dokumentu.

**Wynik:** żadna metoda nie osiągnęła celu. Najlepsze pokrycie to 70% (metoda 1, umowa najmu), a każde streszczenie zawierało co najmniej 2 niezgodności. Szczegóły są w raporcie końcowym.

| | |
|---|---|
| **Zespół** | Wiktor Głowiński (104526), Kamil Brzóska (104513) |
| **Grupa** | Grupa laboratoryjna 5 |
| **Raport** | `Raport końcowy – Co jest w tej umowie.pdf` |

---

## Dokumenty testowe

| Plik | Opis | Długość |
|---|---|---|
| `dokumenty/umowa_najmu.txt` | Wzór umowy najmu lokalu użytkowego (Gmina Miasto Zakopane), 11 paragrafów | 3 021 słów, ok. 8,5 tys. tokenów |
| `dokumenty/Regulamin świadczenia Usług Telekom.txt` | Regulamin świadczenia usług telekomunikacyjnych P4 Sp. z o.o. (2010), 18 paragrafów | 6 684 słów, ok. 17,5 tys. tokenów |

Oba dokumenty są ogólnodostępne. Teksty zostały oczyszczone z nagłówków stron, numeracji i błędów podziału wierszy.

**Projekt nie obejmuje:** rozpoznawania tekstu ze skanów (OCR), interfejsu graficznego ani oceny, czy zapisy są poprawne prawnie.

---

## Struktura repozytorium

```
.
├── dokumenty/                 # dokumenty wejściowe (.txt)
├── wzorzec.json               # lista 10 kluczowych zapisów dla każdego dokumentu
├── streszczanie.py            # metoda 1 i metoda 2, trzy wersje promptów
├── streszczenia/              # streszczenia bazowe (.txt) i ich statystyki (.json)
├── streszczenia_korekta1/     # streszczenia po korekcie 1 (nieoceniane)
├── streszczenia_korekta2/     # streszczenia po korektach 1 i 2
├── ocena.py                   # liczy miary i zapisuje wyniki_N.csv
├── ocena_reczna_1.json        # ręczna ocena streszczeń bazowych
├── ocena_reczna_2.json        # ręczna ocena streszczeń po korektach
├── wyniki_1.csv               # wyniki bazowe (zadanie 4)
├── wyniki_2.csv               # wyniki po korektach (zadanie 5)
├── Raport końcowy – Co jest w tej umowie.pdf
└── README.md
```

## Wymagania

- Python 3.10 lub nowszy. Skrypty korzystają tylko z biblioteki standardowej, więc nie trzeba instalować pakietów.
- Serwer z modelem: **LM Studio** (użyte w projekcie) albo **Ollama** (obsługiwana przez ten sam skrypt).
- Model `qwen2.5-7b-instruct` (Q4_K_M, ok. 4,7 GB) i ok. 8 GB wolnej pamięci RAM lub VRAM.

## Przygotowanie modelu

**LM Studio (użyte w projekcie):**
1. Pobierz model `qwen2.5-7b-instruct`, wersja Q4_K_M.
2. Załaduj go z ustawieniem **Context Length: 24576**. Skrypt nie może zmienić tego ustawienia sam.
3. W zakładce Developer kliknij **Start Server** (port 1234).

**Ollama:**
```bash
ollama pull qwen2.5:7b
```
Kontekst ustawia sam skrypt (`num_ctx`), więc nic więcej nie trzeba konfigurować.

## Uruchomienie

Na Windowsie zamiast `python` może być potrzebne `py`.

```bash
# metoda 1, prompty bazowe
python streszczanie.py --dokument dokumenty/umowa_najmu.txt --metoda 1 \
  --backend lmstudio --model qwen2.5-7b-instruct

# metoda 2 po korektach (fragmenty po 9000 znaków, prompty korekty 2)
python streszczanie.py --dokument "dokumenty/Regulamin świadczenia Usług Telekom.txt" --metoda 2 \
  --backend lmstudio --model qwen2.5-7b-instruct \
  --wersja korekta2 --max-znakow 9000 --wyjscie streszczenia_korekta2
```

| Flaga | Domyślnie | Znaczenie |
|---|---|---|
| `--dokument` | – | ścieżka do pliku `.txt` (wymagana) |
| `--metoda` | – | `1` albo `2` (wymagana) |
| `--backend` | `ollama` | `ollama` albo `lmstudio` |
| `--model` | `qwen2.5:7b` | nazwa modelu na serwerze; w LM Studio np. `qwen2.5-7b-instruct` |
| `--wersja` | `baza` | wersja promptów: `baza`, `korekta1`, `korekta2` |
| `--max-znakow` | `4500` | długość fragmentu w metodzie 2 |
| `--num-ctx` | `24576` | długość kontekstu; w LM Studio musi być równa ustawieniu przy ładowaniu modelu |
| `--wyjscie` | `streszczenia` | folder na wyniki |

Każde uruchomienie zapisuje `<dokument>_metoda<N>.txt` ze streszczeniem i `.json` ze statystykami (tokeny, czas, liczba zapytań, powtórzenia, kompletność wejścia). Jeśli dokument się nie zmieścił, odpowiedź została ucięta albo model powtarza punkty, skrypt wypisuje komunikat `UWAGA`.

## Ustawienia modelu

| Parametr | Wartość | Dlaczego |
|---|---|---|
| `temperature` | `0` | powtarzalne wyniki, mniej dopowiadania faktów |
| `num_ctx` / Context Length | `24576` | planowane 16384 nie mieściło regulaminu w metodzie 1 |
| `max_tokens` / `num_predict` | `1500` | limit odpowiedzi chroni przed zapętleniem modelu |
| `repeat_penalty` | `1.1` | zniechęca do powtarzania tych samych punktów |

Przed streszczaniem puste pola wzoru umowy (ciągi kropek) są zamieniane na `[puste pole]`. Model przepisywał je znak po znaku i wpadał w pętlę.

## Wersje promptów

| Wersja | Zmiany |
|---|---|
| `baza` | prompt systemowy (tylko treść dokumentu, dokładne liczby), lista 10–15 punktów z numerami paragrafów |
| `korekta1` | zakaz zamiany ról stron, notatki z fragmentów ograniczone do 4–5 punktów, płaska lista 10–12 punktów |
| `korekta2` | 10–12 punktów obejmujących cały dokument od § 1 do końca, lista obszarów tematycznych, zakaz łączenia faktów z różnych paragrafów |

W wynikach po korektach fragmenty w metodzie 2 miały 9000 znaków zamiast 4500.

---

## Sposób oceny

Dla każdego dokumentu przygotowano listę 10 kluczowych zapisów (`wzorzec.json`). Każdy zapis ma numer paragrafu, opis i listę kluczowych faktów. Listę dla umowy przygotował Wiktor Głowiński, dla regulaminu Kamil Brzóska.

Każde streszczenie oceniono ręcznie i zapisano w `ocena_reczna_N.json`:
- **zapis znaleziony:** jest główny sens i co najmniej jeden kluczowy fakt; zapis z odwróconym sensem się nie liczy,
- **niezgodność:** zdanie sprzeczne z dokumentem albo dodające fakt, którego w nim nie ma,
- błędne numery paragrafów są odnotowane w uwagach, ale nie liczą się jako niezgodności.

Skrypt `ocena.py` liczy z tego miary i zapisuje CSV:

```bash
python ocena.py --podpowiedz                                          # które kluczowe fakty występują w streszczeniach
python ocena.py                                                       # ocena_reczna_1.json -> wyniki_1.csv
python ocena.py --ocena ocena_reczna_2.json --wyjscie wyniki_2.csv    # wyniki po korektach
```

Podpowiedź porównuje początki słów, więc daje też fałszywe trafienia. Decyzję zawsze podejmuje człowiek.

## Wyniki

| Dokument | Metoda | Pokrycie (baza → korekta 2) | Niezgodności | Słowa | Zapytania |
|---|---|---|---|---|---|
| Umowa najmu | 1 | 50% → **70%** | 3 → 2 | 367 → 244 | 1 → 1 |
| Umowa najmu | 2 | 50% → 50% | 2 → 2 | 313 → 222 | 8 → 4 |
| Regulamin | 1 | 30% → 40% | 4 → 2 | 401 → 285 | 1 → 1 |
| Regulamin | 2 | 50% → **60%** | 4 → 2 | 600 → 332 | 18 → 8 |

- Żadna konfiguracja nie spełnia celu: pokrycie ≥ 80% przy zerze niezgodności.
- Metoda 1 lepiej streszcza krótszy dokument, a metoda 2 dłuższy. Średnio obie metody osiągnęły po korektach po 55% pokrycia.
- W obrębie jednej rundy metoda 2 była 2–5 razy wolniejsza od metody 1. Czasów z obu rund nie porównujemy, bo różnią się z przyczyn sprzętowych.
- Najczęstszy błąd to odwrócenie ról stron, na przykład kara przypisana niewłaściwej stronie.

Analiza błędów, wnioski i ograniczenia badania są w raporcie końcowym.

---

## Podział pracy

| Nr | Zadanie | Osoba | Efekt |
|---|---|---|---|
| 1 | Pozyskanie i oczyszczenie dokumentów | K. Brzóska | `dokumenty/` |
| 2 | Lista kluczowych zapisów | W. Głowiński (umowa), K. Brzóska (regulamin) | `wzorzec.json` |
| 3 | Implementacja metody 1 i 2 | W. Głowiński (m. 1), K. Brzóska (m. 2) | `streszczanie.py` |
| 4 | Streszczenia bazowe i ocena | W. Głowiński | `wyniki_1.csv` |
| 5 | Dwie korekty promptów i fragmentów, ponowna ocena | K. Brzóska | `wyniki_2.csv` |
| 6 | Raport końcowy | W. Głowiński | raport PDF |
| 7 | Porządki w kodzie, README, archiwum | K. Brzóska | `projekt_6.zip` |
