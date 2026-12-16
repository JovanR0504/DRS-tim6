# Odgovori asistenata (sažetak)

Original (pitanja i odgovori): https://docs.google.com/document/d/17BS42MCgEel5LBQhGLmT53ljcOulKy17/edit
Ovo je sažetak za tim i AI alate. Kada je nešto nejasno, važi original. Stanje: 16.12.

## Obavezno – utiče na kod

| Pravilo | Šta to znači za nas | Ko |
|---|---|---|
| Mora da se koristi biblioteka **`multiprocessing`** (sa vežbi). RQ/Celery/Redis red **nisu zamena**, mogu samo dodatno. | Bar na smislenim mestima koristiti `multiprocessing.Process`/`Pool`: ocena prognoze (po danu), PDF izveštaj, slanje imejla. Trenutni `email-worker` je zaseban kontejner bez `multiprocessing` – treba ga dopuniti. | D (prognoza), A (PDF), B (imejl) |
| Imejl na odbrani mora **stvarno da stigne** na adresu korisnika (Gmail SMTP sa app password-om, Brevo ili drugi pravi SMTP). **Mailpit ne važi na odbrani**, samo za razvoj. | Za demo postaviti `MAIL_*` u `.env` (ne commit-uje se). Slanje i dalje u zasebnom procesu. | B |
| Ključna logika mora biti naša, ne gotova biblioteka kao „crna kutija“: **circuit breaker (stanja u Redis-u), keširanje, invalidacija keša, algoritam povoljnosti**. | Dodatne biblioteke jesu dozvoljene, ali ovo pišemo sami i moramo da objasnimo. | A (keš), D (CB, algoritam) |
| Pokretanje na više računara: **frontend, backend i baza na 3 računara**. | Ostale komponente po izboru; bez dodatnih kontejnera po želji. | D (na kraju), svi |
| Na odbrani svaki član mora da zna da objasni **bilo koji deo projekta**, ne samo svoj. | Čitajte i tuđe PR-ove; pregled PR-a je i priprema za odbranu. | svi |

## Pravila za funkcionalnosti

- **Kontrolna tačka 1:** prve tri celine iz „Specifikacija zadatka“ (autentifikacija, korisnici, lokacije).
- **Ocena lokacije:** autor **ne sme** da oceni svoju lokaciju (ocenjuju „ostali korisnici“). → C
- **Brisanje autora:** dozvoljena su dva načina (samo nalog uz čuvanje lokacija, ili nalog sa svim podacima),
  ali ponašanje mora biti dosledno i dokumentovano, a baza konzistentna. Admin sme da obriše lokaciju
  čiji je autor obrisan. → B i C zajedno (vidi `docs/admin-api.md`, strani ključevi)
- **Najveći ulov na profilu autora:** najteža riba uhvaćena na **njegovim lokacijama**
  (ako bismo uzeli njegov lični ulov, mora da piše u dokumentaciji).
- **Rangiranje autora:** prosek prosečnih ocena njegovih ocenjenih lokacija je prihvatljiv, uz obrazloženje
  (lokacije bez ocena se ne računaju – dosledno).
- **Prognoza:** formula temperatura 40 %, vetar 35 %, stabilnost pritiska 25 % je prihvaćena, ako je
  matematički definisana i obrazložena. Računa se **za svaki dan** prognoze **u zasebnom procesu**; prikazuju
  se ocena, kategorija i preporuka, kao i temperatura, brzina i pravac vetra i pritisak. → D

## Slobodno biramo (uz obrazloženje na odbrani)

- Trajanje JWT tokena i TTL u Redis-u. Kod nas: token 60 min, blokada prijave 15 min posle 3 promašaja,
  crna lista do isteka tokena.
- WebSocket obaveštenja samo trenutno povezanim korisnicima, bez istorije – prihvatljivo.
- Slike mogu i u MySQL-u kao BLOB (lakše za pokretanje na više računara); trenutno su fajlovi.
- Dodatne biblioteke su dozvoljene (npr. Flask-Migrate, Flask-JWT-Extended, ReportLab, React Router...),
  ali morate znati da objasnite sve što koristite. SQLite nije dozvoljen; React samo uz Vite.

## Nije obavezno
- Automatski testovi, pokrivenost koda i CI – nisu traženi (naše testove ipak zadržavamo, čuvaju od regresija).
- Format dokumentacije – dovoljan je README sa uputstvom za pokretanje i opcioni kratak opis API-ja.

## Otvoreno
- Asistente **`gordiic`** i **`PetarPR20`** treba dodati na GitHub repo (obavezno) – još nisu dodati.
- Pitanje 11 („da li svi članovi moraju da prisustvuju KT1“) još nema odgovor.
