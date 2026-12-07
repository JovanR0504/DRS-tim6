# Pregled zahteva (sažetak specifikacije)

Zvanična specifikacija je PDF sa predmeta; ovo je radni spisak za tim i AI alate.
Kada je nešto nejasno, važi PDF.

## Komponente
Client (React + Vite) · Engine (Flask, REST + WebSocket) · MySQL (ORM) · Redis · Open-Meteo (spoljni API).
Svaka komponenta u svom Docker kontejneru.

## Kontrolna tačka 21.12.
1. **Autentifikacija**
   - Prijava emailom i lozinkom, JWT.
   - Redis: brojanje neuspešnih prijava; posle 3 blokada ~15 min (ključ sa TTL-om).
   - Odjava: token na crnu listu u Redis-u do isteka.
2. **Upravljanje korisnicima**
   - Registracija: ime, prezime, email, datum rođenja, pol, država, ulica, broj. Nova uloga: ribolovac.
   - Ribolovac šalje zahtev za ulogu autora; admin odobrava/odbija (odbijanje uz razlog), korisniku stiže imejl.
   - Admin: lista svih korisnika, brisanje naloga, zahtevi u realnom vremenu (WebSocket).
   - Korisnik menja sve podatke profila i dodaje sliku profila.
3. **Ribolovne lokacije**
   - Samo autor dodaje: naziv, lat (−90..90), lon (−180..180) obavezno, tip vode, ciljne ribe (1+),
     sezona i doba dana, trajanje izleta, težina (početnik/srednji/napredni), preporučen broj ribolovaca,
     oprema i mamci, koraci/tehnika, slika, oznake (noćni ribolov, besplatno, za decu, potrebna dozvola).
   - Izmena/brisanje samo autor te lokacije.
   - Ostali: ocena 1–5, omiljene, komentar.

## Posle kontrolne tačke
- **Dnevnik ulova**: vrsta, težina (kg), dužina (cm), datum, slika (opciono); svoje zapise vidi/menja/briše;
  na lokaciji lista ulova i rekordni ulov.
- **Prognoza**: Open-Meteo po koordinatama; temperatura, vetar (brzina, pravac), pritisak, 3–5 dana;
  ocena 0–100 (0–39 nepovoljno, 40–69 umereno, 70–100 povoljno) + preporuka; formulu definišemo sami.
  Timeout + circuit breaker; ako API ne radi → poslednji podatak iz keša uz napomenu, inače poruka da prognoza nije dostupna.
- **Omiljene i praćenje**: praćenje lokacije → WebSocket obaveštenje o novom ulovu.
- **Komentari**: naslov, tekst, slika (opciono); autoru lokacije stiže imejl (ko, koja lokacija, tekst).
- **Profil autora**: osnovni podaci, datum pridruživanja, broj lokacija, prosečna ocena, najveći ulov, lista lokacija.
- **Izveštaj (admin)**: broj korisnika (autori/ribolovci) i lokacija; PDF: top 5 autora po prosečnoj oceni,
  najčešće ulovljena vrsta, ukupan broj ulova.
- **Redis keš**: vremenski podaci (TTL), najpopularnije lokacije, top autori; invalidacija pri
  dodavanju/izmeni/brisanju lokacije, novoj oceni, promeni omiljenih. TTL i strategija moraju biti definisani.
- **Procesi**: ocena prognoze u worker procesu, PDF izveštaj, slanje imejla (ne blokira HTTP zahtev).

## Opšte napomene
Validacija na klijentu i serveru · hešovane lozinke · ORM · virtuelno okruženje (pipenv) ·
podaci za testiranje na odbrani · pokretanje na više računara.

## Bodovi
Flask + baza 51 · zaseban UI 10 · Redis 14 · procesi 5 · Docker (sve komponente) 10 ·
više računara 5 · prisustvo do 5 → ukupno × 0.9.
