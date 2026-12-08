# Kebab Index – frontend

Interfejs aplikacji Kebab Index.

- Next.js 16 (App Router), React 19, TypeScript
- komponenty [shadcn/ui](https://ui.shadcn.com) na Base UI, Tailwind CSS 4
- ikony [Lucide](https://lucide.dev)

## Uruchomienie

Najpierw trzeba uruchomić backend (instrukcja w [`backend/README.md`](../backend/README.md)).
Potrzebny jest Node.js 20+.

```bash
npm install
npm run dev
```

Aplikacja działa pod <http://localhost:3000>. Zapytania do `/api/*` są przekazywane do
backendu, domyślnie pod `http://localhost:8000`. Inny adres podaje się w zmiennej
`API_URL`:

```bash
API_URL=http://localhost:8001 npm run dev         # bash
$env:API_URL="http://localhost:8001"; npm run dev # PowerShell
```

Wersja produkcyjna:

```bash
npm run build
npm run start
```

Konta demo z migracji backendu (hasło `demo12345`):

| Rola | E-mail |
| --- | --- |
| administrator | `demo.admin@example.com` |
| właściciel (Piastowski Döner, Opole) | `demo.wlasciciel@example.com` |
| użytkownik | `demo.ania@example.com` |

## Role

| Rola | Co może |
| --- | --- |
| gość | przeglądać rankingi, lokale i opinie, szukać otwartych lokali w pobliżu, założyć konto |
| użytkownik | + dodawać i usuwać swoje opinie, zgłaszać opinie, edytować profil, dodać własny lokal |
| właściciel | + edytować godziny otwarcia i menu swoich lokali |
| administrator | + rozpatrywać zgłoszenia, zarządzać kontami, rolami, lokalami i właścicielami |

Nagłówek pokazuje linki zależnie od roli: Rankingi, W pobliżu, Dodaj lokal, profil
i Wyloguj dla zalogowanych oraz Panel administratora dla administratora.

## Ekrany

### Rankingi – `/`

Lista miast z wyszukiwarką. Kliknięcie miasta otwiera jego ranking.

### Ranking miasta – `/cities/{id}`

PU.01, WF.04, WF.05, WF.13

- Ranking lokali według Kebab Index (0–100) z pozycją, adresem i liczbą opinii.
- Lista „Ranking” przełącza między rankingiem ogólnym a rankingiem w jednej kategorii
  (sos, mięso, porcja, czystość, przeżywalność). W kategorii widać średnią ocenę i
  liczbę głosów.
- Lokale z mniej niż 5 opiniami są na końcu z oznaczeniem "Za mało ocen".
- Po 20 lokali na stronę.

### Lokal – `/venues/{id}`

PU.03, PU.06, PU.07, WF.01, WF.09

- Kebab Index i średnie w pięciu kategoriach, znacznik "Otwarte teraz" / "Zamknięte",
  godziny otwarcia na cały tydzień i menu z cenami.
- Formularz opinii: ocena 1–5 w każdej kategorii i opcjonalny komentarz (do 1000
  znaków). Po zapisaniu wskaźnik od razu się aktualizuje, a jeśli użytkownik zdobył
  nową odznakę, pokazuje się komunikat. Druga opinia o tym samym lokalu kończy się
  błędem.
- Lista opinii (po 10 na stronę) z sortowaniem: najnowsze, najwyżej i najniżej
  oceniane.
- Przy cudzej opinii przycisk "Zgłoś" otwiera pole na powód (10–500 znaków). Autor i
  administrator mogą opinię usunąć po potwierdzeniu.
- Właściciel lokalu i administrator widzą przycisk "Edytuj".
- Gość widzi zaproszenie do zalogowania zamiast formularza.

### W pobliżu – `/nearby`

PU.02, WF.11, WF.12

- Po kliknięciu "Użyj mojej lokalizacji" przeglądarka pyta o zgodę na lokalizację.
- Pokazuje lokale **otwarte w tej chwili** w wybranym promieniu (1–50 km), także te
  czynne po północy, z odległością i godziną zamknięcia.
- Sortowanie po odległości, ocenie lub nazwie.
- Gdy nic nie ma, ekran proponuje większy promień.

### Logowanie – `/login` i rejestracja – `/register`

PU.04, PU.05, WF.06, WF.07

- Rejestracja: e-mail, nazwa (3–50 znaków) i hasło (min. 8 znaków). Zajęty e-mail
  lub nazwa dają komunikat przy formularzu.
- Logowanie e-mailem i hasłem. Błędne dane i konto dezaktywowane mają osobne
  komunikaty.
- Sesja jest trzymana w przeglądarce. Po wygaśnięciu tokenu lub dezaktywacji konta
  użytkownik jest automatycznie wylogowywany.

### Profil – `/profile`

WF.15

- E-mail, rola, liczba opinii i data założenia konta.
- Zdobyte odznaki: Debiutant (1 opinia), Smakosz (3), Krytyk (10).
- "Moje lokale" z linkiem do edycji każdego i przyciskiem "Dodaj lokal".
- Edycja profilu: miasto, adres awatara i opis (do 500 znaków).

### Dodaj lokal – `/venues/new`

Rozszerzenie poza wymagania z etapu 1: zalogowany użytkownik może sam dodać swój lokal i
zostaje jego właścicielem.

- Miasto, nazwa, adres i współrzędne. Współrzędne można wpisać, ustalić z adresu
  przyciskiem „Ustal z adresu” (OpenStreetMap, przez backend) albo pobrać przyciskiem
  „Użyj mojej lokalizacji”. Ten sam przycisk „Ustal z adresu” jest w panelu administratora.
- Po zapisaniu od razu otwiera się edycja lokalu, żeby ustawić godziny i menu.

### Edycja lokalu – `/venues/{id}/edit`

PU.08, WF.14, WNF.08

- Godziny otwarcia: dla każdego dnia pole "otwarte" i godziny od–do. Godzina
  zamknięcia wcześniejsza niż otwarcia oznacza zamknięcie po północy (np. 11:00–04:00).
- Menu: zmiana nazwy i ceny pozycji, usuwanie i dodawanie nowych. Każda pozycja
  zapisuje się osobno.
- Kto nie jest właścicielem lokalu ani administratorem, dostaje komunikat o braku
  dostępu.

### Panel administratora – `/admin`

PU.09, PU.10, WF.08, WF.10

Trzy zakładki:

- **Zgłoszenia** – lista z filtrem statusu (oczekujące, zaakceptowane, odrzucone,
  wszystkie). Przy każdym zgłoszeniu: lokal, autor i treść opinii, powód, kto zgłosił i
  ile oczekujących zgłoszeń ma ta opinia. "Zaakceptuj" ukrywa opinię, "Odrzuć"
  zostawia ją widoczną.
- **Użytkownicy** – wyszukiwanie po e-mailu lub nazwie, zmiana roli i
  dezaktywacja/aktywacja konta. Swojego konta administrator nie może zmienić.
- **Lokale** – dodanie lokalu, przypisanie właściciela (ID użytkownika i ID
  lokalu) oraz dezaktywacja/przywrócenie lokalu po ID. Dezaktywowany lokal znika z
  wyszukiwarki, rankingów i swojej strony, ale jego opinie zostają.

## Walidacja i komunikaty

- Formularze sprawdzają wymagane pola, długości tekstów i zakresy liczb już w
  przeglądarce, zanim cokolwiek trafi do backendu.
- Błędy z backendu są wyświetlane po polsku przy formularzu, którego dotyczą. Przy
  błędach walidacji dochodzi szczegół z backendu, np. które pole jest niepoprawne.
- Puste stany mają własne komunikaty, np. "Brak opinii" albo "Nie znaleziono miast".
- Przy logowaniu, rejestracji, dodawaniu opinii i lokalu przycisk pokazuje wskaźnik
  ładowania i jest zablokowany do końca zapisu.

## Testy

Testy end-to-end w [Playwright](https://playwright.dev) są w folderze `e2e`:

```bash
npm run test:e2e
```

Polecenie samo uruchamia:

- backend na porcie 8010 ze skryptem `backend/scripts/e2e_server.py`, który przy każdym
  starcie tworzy od nowa bazę `<nazwa>_e2e` z migracjami, danymi demo i kontami testowymi
  (`e2e.admin@example.com` i `e2e.owner@example.com`, hasło `e2e12345`),
- frontend na porcie 3100, połączony z tym backendem.

Baza deweloperska nie jest więc ruszana. Testy używają zainstalowanego Chrome'a.
Bez niego: `npx playwright install chromium` i `PW_CHANNEL=chromium npm run test:e2e`.
Raport z ostatniego uruchomienia: `npx playwright show-report`.

| Plik | Scenariusze |
| --- | --- |
| `rankings.spec.ts` | ranking miasta i w kategorii, „za mało ocen”, szczegóły lokalu, lokal bez opinii |
| `auth.spec.ts` | rejestracja i logowanie, zajęty e-mail, złe hasło, za krótkie hasło |
| `reviews.spec.ts` | dodanie opinii z odznaką, druga opinia odrzucona, usunięcie własnej opinii |
| `admin.spec.ts` | zgłoszenie i jego akceptacja, dezaktywacja konta, zmiana roli, brak dostępu do panelu |
| `owner.spec.ts` | edycja godzin i menu, walidacja ceny, brak dostępu do cudzego lokalu, dodanie własnego lokalu |
| `nearby.spec.ts` | otwarte lokale z odległością, sortowanie, brak wyników i większy promień |
