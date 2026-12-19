# Podela rada

Svako radi svoju celinu i na backendu i na frontendu, da bi mogao sam da je odbrani.

| Član | Do kontrolne tačke (21.12.) | Posle kontrolne tačke |
|---|---|---|
| **A – infrastruktura + auth** (Jovan) | Osnova repoa (struktura, docker-compose, app factory, config), model User, registracija, prijava (JWT), Redis blokada posle 3 neuspešne prijave, odjava (crna lista), dekoratori za uloge; stranice Login/Register | Redis keš (popularne lokacije, top autori, TTL, invalidacija), admin statistika, PDF izveštaj u zasebnom procesu |
| **B – korisnici + admin** | Izmena profila i slika, zahtev za ulogu autora, admin (lista/brisanje korisnika, odobri/odbij sa razlogom), imejl u zasebnom procesu, WebSocket za zahteve; frontend za sve to | Dnevnik ulova, praćenje lokacije + WebSocket obaveštenja, profil autora |
| **C – lokacije** | Model lokacije, CRUD samo za autora, validacija, slika, ocene, omiljene, osnovni komentari; frontend lista/detalji/forma | Komentari + imejl autoru, podaci za testiranje (seed), testovi |
| **D – frontend osnova + prognoza** (Lazar) | Prvo: React + Vite, rutiranje, layout, API klijent sa JWT-om, zaštićene rute po ulozi, Dockerfile za klijent; zatim pomaže C-u oko frontenda | Prognoza (Open-Meteo, timeout, circuit breaker, keš rezerva, algoritam u worker procesu), Docker za sve i pokretanje na više računara |

## Raspored do kontrolne tačke
- **7–9.12.** A: osnova backenda u `main`. D: osnova frontenda u `main`. B i C u međuvremenu modeluju tabele.
- **9–18.12.** Svako na svojoj grani `feature/...`, pull request ka `main`, kolega pregleda pre spajanja.
- **19–20.12.** Spajanje, podaci za testiranje, provera kroz `docker compose up`.
- **21.12.** Kontrolna tačka.

## Pravila za git
- Nikad direktno na `main`; uvek grana `feature/<opis>` i pull request.
- Mali commit-ovi sa jasnom porukom (istorija je dokaz kako je projekat nastajao).
- Pre pull request-a: `git pull origin main`, reši konflikte, pokreni testove.
- `.env` se nikad ne commit-uje.
