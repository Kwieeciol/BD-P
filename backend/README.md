# Kebab Index – backend

API aplikacji Kebab Index.

- Python 3.13, FastAPI, asyncpg
- PostgreSQL, migracje w [yoyo-migrations](https://ollycope.com/software/yoyo/latest/)
- dokumentacja API: OpenAPI + [Scalar](https://scalar.com) pod `/docs`, po polsku (domyślnie)
  i po angielsku (`docs.pl.json`, `docs.json`)
- testy: pytest + httpx

## Uruchomienie

Potrzebne są Python 3.13+, [uv](https://docs.astral.sh/uv/) i działający PostgreSQL.

1. Instalacja zależności:

   ```bash
   uv sync --group dev
   ```

2. Plik `.env` w folderze `backend`:

   ```ini
   DATABASE_URL=postgresql://postgres:haslo@localhost:5432/kebab_index
   JWT_SECRET=dowolny-dlugi-losowy-ciag
   TEST_DATABASE_URL=postgresql://postgres:haslo@localhost:5432/kebab_index_test
   ```

3. Plik `yoyo.ini`:

   ```ini
   [DEFAULT]
   sources = migrations
   database = postgresql://postgres:haslo@localhost:5432/kebab_index
   batch_mode = on
   ```

   Zastosowanie migracji:

   ```bash
   uv run yoyo apply
   ```

4. Uruchom serwer:

   ```bash
   uv run --with uvicorn uvicorn server:app --reload
   ```

API działa pod <http://localhost:8000>, a dokumentacja pod <http://localhost:8000/docs>.


## Testy

```bash
uv run pytest
```

Testy tworzą od zera osobną bazę `<nazwa>_test`, nakładają migracje i każdy test
wykonują w transakcji, którą potem wycofują. Obejmują wszystkie endpointy, uprawnienia ról, walidację i kody błędów.

## Wydajność

Wymagania WNF.03 (ranking miasta z 500 lokalami < 2 s) i WNF.07 (wyszukiwanie w
pobliżu < 1 s) sprawdza skrypt:

```bash
uv run python scripts/benchmark.py
```

Tworzy tymczasową bazę `<nazwa>_bench`, wypełnia ją danymi w skali prognozy z etapu 2
([`scripts/bench_data.sql`](scripts/bench_data.sql): 5000 użytkowników, 2000 lokali,
w tym 500 we Wrocławiu, ok. 25 000 recenzji i 125 000 ocen), mierzy 20 wywołań każdego
endpointu przez API i usuwa bazę. Przykładowy wynik:

```
                      mediana      max  limit
ranking Wrocławia        60ms     93ms     2s  ok
ranking: sos             30ms     36ms     2s  ok
otwarte, 5 km            98ms    114ms     1s  ok
otwarte, 50 km          100ms    168ms     1s  ok
szczegóły lokalu          3ms      6ms     1s  ok
opinie lokalu             3ms      4ms     1s  ok
```
