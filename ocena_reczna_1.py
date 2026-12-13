{
  "opis": "Ręczna ocena streszczeń bazowych (zadanie 4). Zapis z wzorca uznajemy za znaleziony, gdy streszczenie oddaje jego główny sens i zawiera co najmniej jeden kluczowy fakt. Niezgodność = zdanie sprzeczne z dokumentem albo z niego niewynikające (błędne numery paragrafów odnotowujemy w uwagach, ale nie liczymy).",
  "oceniajacy": "W. Głowiński",
  "oceny": [
    {
      "dokument": "umowa_najmu",
      "metoda": 1,
      "streszczenie": "streszczenia/umowa_najmu_metoda1.json",
      "znalezione": {
        "N1": "pkt 1–3: Gmina Miasto Zakopane, 135,60 m², Aleja 3 Maja 5, działalność handlowo-usługowa",
        "N4": "pkt 5–6: adaptacja na koszt Najemcy, bez zwrotu nakładów, zmiany za pisemną akceptacją",
        "N5": "pkt 14–16: czynsz z góry do 15. dnia, VAT 23%, waloryzacja GUS (brak obniżki 50% i roku 2028)",
        "N6": "pkt 9, 11–13: podatek od nieruchomości, deklaracja odpadowa (brak zaliczek na media)"
      },
      "niezgodnosci": [
        {"punkt": 2, "zdanie": "Lokal ... należy do Wspólnoty Mieszkaniowej INFINIUM", "dlaczego": "Dokument mówi, że działka należy do Wspólnoty Mieszkaniowej przy ul. Aleja 3 Maja 5; lokal wynajmuje Gmina. Nazwa INFINIUM pochodzi z innego ustępu."},
        {"punkt": 10, "zdanie": "czynsz ... obliczony według stawki czynszu obowiązującej w dniu sporządzenia aktu notarialnego", "dlaczego": "Ta stawka dotyczy tylko kwoty w akcie o poddaniu się egzekucji (§ 5 ust. 10), nie wysokości czynszu."},
        {"punkt": 15, "zdanie": "zapłaty podatku VAT ... zł brutto ... plus podatek VAT ... zł netto", "dlaczego": "Zamienione netto i brutto; dokument mówi o czynszu netto plus VAT = brutto."}
      ],
      "uwagi": "Model się zapętlił: punkty 16–58 to powtórzenia punktu o czynszu, odpowiedź ucięta w połowie słowa po zapełnieniu całego kontekstu (8475 + 7909 = 16384 tokenów). W JSON zapisany model 'qwen2.5-7b' zamiast 'qwen2.5-7b-instruct' jak w pozostałych uruchomieniach. Błędne paragrafy m.in. w pkt 1, 4, 14. WYNIK DO POWTÓRZENIA po poprawce skryptu."
    },
    {
      "dokument": "umowa_najmu",
      "metoda": 2,
      "streszczenie": "streszczenia/umowa_najmu_metoda2.json",
      "znalezione": {
        "N1": "pkt 1: lokal nr C, 135,60 m², Aleja 3 Maja 5",
        "N2": "pkt 4: zakaz podnajmu bez pisemnej zgody pod rygorem nieważności",
        "N3": "pkt 6: lista zakazanych działalności",
        "N4": "pkt 8 (nakłady za zgodą), pkt 15 (brak zwrotu nakładów – ale z błędem, patrz niezgodności)",
        "N5": "pkt 20, 26: VAT 23%, obniżka 50%, płatność z góry do 15. dnia (brak waloryzacji)",
        "N6": "pkt 21–25: zaliczki u Zarządcy, prąd bezpośrednio, podliczniki, odpady, podatek",
        "N7": "pkt 29–32: zaspokojenie z kaucji, uzupełnienie w 7 dni, zwrot w ciągu miesiąca",
        "N8": "pkt 12, 16: przesłanki rozwiązania, wypowiedzenie 3-miesięczne z ważnego interesu",
        "N9": "pkt 17: akt notarialny do 24 czynszów brutto",
        "N10": "pkt 14, 33–37: zwrot w 14 dni, kary 5% i 10%, odszkodowanie ponad kary"
      },
      "niezgodnosci": [
        {"punkt": 15, "zdanie": "Nakłady ... nie zostaną zwrócone Wynajmującemu", "dlaczego": "Nakłady nie są zwracane Najemcy (§ 5 ust. 7)."},
        {"punkt": 18, "zdanie": "Wynajmujący ma prawo do wypowiedzenia umowy w terminie 14 dni od zawarcia", "dlaczego": "Wypowiedzenie przysługuje w ciągu 7 dni od upływu 14-dniowego terminu na dostarczenie aktu notarialnego (§ 5 ust. 11)."},
        {"punkt": 19, "zdanie": "Termin dostarczenia wynagrodzenia w celu utrzymania umowy wynosi 7 dni", "dlaczego": "Takiego zapisu nie ma w dokumencie."},
        {"punkt": 36, "zdanie": "kara 10% za rozwiązanie umowy z winy Najemcy, nie przekraczając dwumiesięcznego czynszu", "dlaczego": "Dla kary z § 8 ust. 1 pkt 3 dokument nie przewiduje limitu."}
      ],
      "uwagi": "46 punktów zamiast 10–12 – to raczej skrócona umowa niż streszczenie. Odpowiedź ucięta na końcu ('zostanieDATED:'). Paragrafy w pkt 14–17 przesunięte (np. § 6 zamiast § 5 ust. 6), bo notatki z fragmentów gubią numer paragrafu."
    },
    {
      "dokument": "regulamin_uslug_telekomunikacyjnych",
      "metoda": 1,
      "streszczenie": "streszczenia/Regulamin świadczenia Usług Telekom_metoda1.json",
      "znalezione": {
        "R1": "pkt 1: P4 Sp. z o.o. jako Operator (brak KRS, NIP, adresu)",
        "R3": "pkt 4: Kaucja, Limit Kredytowy, odrębny rachunek",
        "R5": "pkt 7: ochrona karty SIM, niezwłoczne zgłoszenie utraty",
        "R6": "pkt 10: płatność w 14 dni od wystawienia rachunku",
        "R7": "pkt 11: odpowiedź na reklamację w 30 dni"
      },
      "niezgodnosci": [
        {"punkt": 4, "zdanie": "Operator może wezwać do wpłacenia Kaucji w przypadku niewykonania zobowiązań przez Abonenta", "dlaczego": "Dokument mówi o uzasadnionych wątpliwościach co do możliwości wykonania zobowiązań (§ 7 ust. 2a), a nie o ich niewykonaniu."}
      ],
      "uwagi": "Wejście obcięte: 17449 tokenów przy kontekście 16384 (wejscie_kompletne = false), więc model nie widział całego regulaminu. Brak R2, R4, R8, R9, R10. WYNIK DO POWTÓRZENIA z większym kontekstem."
    },
    {
      "dokument": "regulamin_uslug_telekomunikacyjnych",
      "metoda": 2,
      "streszczenie": "streszczenia/Regulamin świadczenia Usług Telekom_metoda2.json",
      "znalezione": {
        "R2": "pkt 2, 4: forma pisemna, aktywacja do 10 Dni Roboczych (brak odstąpienia konsumenta)",
        "R6": "pkt 7–8: płatność w 14 dni, odsetki ustawowe, zawieszenie usług",
        "R9": "pkt 12: opłata specjalna i odszkodowanie uzupełniające (z błędnym paragrafem § 12 zamiast § 16 ust. 12)"
      },
      "niezgodnosci": [
        {"punkt": 4, "zdanie": "a Abonentowi przysługuje prawo odstąpienia od Umowy lub żądania zwrotu Kaucji", "dlaczego": "Prawo to przysługuje tylko, gdy Operator nie dotrzyma 10-dniowego terminu aktywacji (§ 3 ust. 6); streszczenie podaje je bezwarunkowo."}
      ],
      "uwagi": "Pkt 3 powtarza treść pkt 1 innymi słowami. Streszczenie pokrywa tylko początek (§ 3–5), § 12–13 i § 17 – łączenie 17 notatek w 10–12 punktów zgubiło większość dokumentu (brak reklamacji, wypowiedzenia, kar za przerwy)."
    }
  ]
}