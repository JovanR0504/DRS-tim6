// Prikaz datuma na srpskom. Engine šalje vreme u UTC bez oznake zone
// ("2026-12-19T14:00:00"), pa dodajemo "Z" da ga pregledač prebaci u lokalno vreme.
export function formatDateTime(value) {
  return new Date(`${value}Z`).toLocaleString('sr-Latn-RS', {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

// Današnji datum (lokalni) kao "YYYY-MM-DD", za max na izboru datuma.
export function today() {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}
