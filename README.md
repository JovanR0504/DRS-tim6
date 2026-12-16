# DRS tim 6 – Platforma za razmenu ribolovnih lokacija i ulova

Projekat iz predmeta Distribuirani računarski sistemi 2026/2027.

- Zahtevi: [docs/specifikacija.md](docs/specifikacija.md)
- Podela rada: [docs/podela-rada.md](docs/podela-rada.md)
- Status (šta je gotovo): [docs/status.md](docs/status.md)
- Dogovor za auth (rute, uloge, zaštita): [docs/auth-api.md](docs/auth-api.md)
- Odgovori asistenata: [docs/odgovori-asistenata.md](docs/odgovori-asistenata.md)
- Pravila projekta (i za AI alate): [CLAUDE.md](CLAUDE.md) / [AGENTS.md](AGENTS.md)

## Struktura

```
client/              React + Vite (korisnički interfejs)
engine/              Flask (REST API + WebSocket)
  app/
    models/          SQLAlchemy modeli
    schemas/         marshmallow validacija
    routes/          blueprint-i pod /api
    services/        poslovna logika
    workers/         zasebni procesi (imejl, PDF, prognoza)
  tests/             pytest
docker-compose.yml   MySQL + Redis + Engine (+ Client)
.env.example         primer konfiguracije
```

## Potrebno instalirati
- Python 3.11 i pipenv (`pip install pipenv`)
- Node.js (LTS)
- Docker Desktop (sa WSL2)
- Git

## Pokretanje

1. Napravi `.env` iz primera i promeni lozinke/ključ:
   ```
   cp .env.example .env
   ```
2. **Sve u Docker-u:**
   ```
   docker compose up --build
   ```
   Provera: http://localhost:5000/api/health i http://localhost:5000/api/health/ready
3. **Engine lokalno (za razvoj), baza i Redis u Docker-u:**
   ```
   docker compose up -d mysql redis
   cd engine
   pipenv install --dev
   pipenv run python run.py
   ```
4. **Testovi:**
   ```
   cd engine
   pipenv run pytest
   ```
   Testovi koji koriste bazu rade nad posebnom bazom `ribolov_test` i Redis bazom 15
   (podešava se u `.env`: `TEST_DATABASE_URL`, `TEST_REDIS_URL`). Ako MySQL/Redis nisu pokrenuti,
   ti testovi se preskaču.

   `ribolov_test` se pravi sama samo pri **prvom** pokretanju MySQL kontejnera. Ako ti je MySQL
   pokrenut pre nego što je to dodato, napravi je jednom ručno (iz korena repoa):
   ```
   docker compose exec -T mysql sh -s < mysql-init/01-test-db.sh
   ```

MySQL je na računaru dostupan na portu **3307** (npr. za MySQL Workbench), Redis na 6379.
