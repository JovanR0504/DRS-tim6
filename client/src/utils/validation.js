// Zajedničke provere za forme. Pravila su ista kao na serveru (engine/app/schemas),
// da korisnik grešku vidi odmah, bez slanja zahteva. Server ipak proverava sve ponovo.
// Svaka funkcija vraća poruku greške ili null ako je vrednost ispravna.

export function required(value) {
  return String(value ?? '').trim() ? null : 'Obavezno polje.'
}

export function maxLength(value, max) {
  const length = String(value ?? '').trim().length
  return length >= 1 && length <= max ? null : `Mora imati od 1 do ${max} karaktera.`
}

export function email(value) {
  const text = String(value ?? '').trim()
  if (!text) return 'Obavezno polje.'
  if (text.length > 120) return 'Email može imati najviše 120 karaktera.'
  // Gruba provera oblika "nesto@domen.tld"; tačnu proveru radi server
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(text) ? null : 'Neispravna email adresa.'
}

export function password(value) {
  const text = value ?? ''
  if (text.length < 8 || text.length > 128) return 'Lozinka mora imati od 8 do 128 karaktera.'
  if (!/[A-Za-z]/.test(text) || !/\d/.test(text)) {
    return 'Lozinka mora sadržati bar jedno slovo i bar jednu cifru.'
  }
  return null
}

export function pastDate(value) {
  if (!value) return 'Obavezno polje.'
  // <input type="date"> daje "YYYY-MM-DD", pa se datumi mogu porediti kao tekst
  // (lokalni datum, ne UTC, da posle ponoći ne bi bio jučerašnji)
  const now = new Date()
  const today = [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, '0'),
    String(now.getDate()).padStart(2, '0'),
  ].join('-')
  return value <= today ? null : 'Datum rođenja ne sme biti u budućnosti.'
}

export function numberInRange(value, min, max) {
  const number = Number(value)
  if (value === '' || value === null || Number.isNaN(number)) return 'Mora biti broj.'
  return number >= min && number <= max ? null : `Mora biti između ${min} i ${max}.`
}

// Pomoćnik: od objekta {polje: poruka|null} ostavlja samo greške.
// Primer: const errors = collectErrors({ email: email(form.email), ... })
//         if (Object.keys(errors).length) { setErrors(errors); return }
export function collectErrors(checks) {
  return Object.fromEntries(Object.entries(checks).filter(([, message]) => message))
}
