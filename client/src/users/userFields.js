import { email, maxLength, pastDate, required } from '../utils/validation.js'

// Podaci o korisniku koje koriste i registracija i izmena profila,
// da polja i pravila budu na jednom mestu (isto kao RegisterSchema na serveru).

export const GENDERS = [
  { value: 'male', label: 'Muški' },
  { value: 'female', label: 'Ženski' },
  { value: 'other', label: 'Drugo' },
]

// Tekstualna polja i najveća dužina.
export const NAME_FIELDS = [
  { name: 'first_name', label: 'Ime', max: 50, autoComplete: 'given-name' },
  { name: 'last_name', label: 'Prezime', max: 50, autoComplete: 'family-name' },
]
export const ADDRESS_FIELDS = [
  { name: 'country', label: 'Država', max: 60, autoComplete: 'country-name' },
  { name: 'street', label: 'Ulica', max: 100, autoComplete: 'address-line1' },
  { name: 'street_number', label: 'Broj', max: 10, autoComplete: 'off' },
]

// Provere svih polja osim lozinke: {polje: poruka ili null}.
export function checkUserFields(form) {
  const checks = {
    email: email(form.email),
    date_of_birth: pastDate(form.date_of_birth),
    gender: form.gender ? null : 'Izaberite pol.',
  }
  for (const field of [...NAME_FIELDS, ...ADDRESS_FIELDS]) {
    checks[field.name] = required(form[field.name]) || maxLength(form[field.name], field.max)
  }
  return checks
}

// Posle greške kursor ide na prvo pogrešno polje, da korisnik vidi grešku i kada
// je ona van ekrana. "order" su imena polja po redosledu na formi.
export function focusFirstError(errors, order) {
  const first = order.find((name) => errors[name])
  if (first) document.getElementById(first)?.focus()
}
