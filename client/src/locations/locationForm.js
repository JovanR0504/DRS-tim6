// Polja forme lokacije, provere i pretvaranje u telo zahteva.
// Pravila su ista kao LocationInputSchema na serveru (docs/lokacije-api.md).
import { collectErrors, maxLength, numberInRange, required } from '../utils/validation.js'
import { TAGS } from './labels.js'

export const MAX_FISH = 10
const MAX_IMAGE_BYTES = 2 * 1024 * 1024
const IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp']

// Tekstualna polja: naziv, natpis, najveća dužina, da li je višeredno
export const TEXT_FIELDS = [
  { name: 'season', label: 'Preporučena sezona', max: 100, placeholder: 'npr. proleće i jesen' },
  { name: 'time_of_day', label: 'Doba dana', max: 100, placeholder: 'npr. rano jutro' },
  { name: 'trip_duration', label: 'Trajanje izleta', max: 50, placeholder: 'npr. pola dana' },
]

export const EMPTY_FORM = {
  name: '',
  latitude: '',
  longitude: '',
  water_type: '',
  fish: '', // "šaran, smuđ" – u zahtev ide kao lista
  season: '',
  time_of_day: '',
  trip_duration: '',
  difficulty: '',
  recommended_anglers: '',
  equipment: '',
  technique: '',
  ...Object.fromEntries(Object.keys(TAGS).map((tag) => [tag, false])),
}

// Lokacija sa servera → vrednosti forme (za izmenu)
export function formFromLocation(location) {
  const form = {}
  for (const key of Object.keys(EMPTY_FORM)) {
    form[key] = location[key] ?? EMPTY_FORM[key]
  }
  form.latitude = String(location.latitude)
  form.longitude = String(location.longitude)
  form.recommended_anglers = String(location.recommended_anglers)
  form.fish = location.fish_species.join(', ')
  return form
}

// "šaran, smuđ , ,som" → ["šaran", "smuđ", "som"]
export function parseFish(text) {
  return text
    .split(',')
    .map((name) => name.trim())
    .filter(Boolean)
}

function checkFish(text) {
  const names = parseFish(text)
  if (names.length === 0) return 'Unesite bar jednu ciljnu ribu.'
  if (names.length > MAX_FISH) return `Unesite od 1 do ${MAX_FISH} ciljnih riba.`
  if (names.some((name) => name.length > 60)) return 'Naziv ribe može imati najviše 60 karaktera.'
  const lower = names.map((name) => name.toLocaleLowerCase('sr'))
  if (new Set(lower).size !== lower.length) return 'Ista riba je navedena više puta.'
  return null
}

function checkAnglers(value) {
  const message = numberInRange(value, 1, 50)
  if (message) return message
  return Number.isInteger(Number(value)) ? null : 'Mora biti ceo broj.'
}

export function checkImage(file) {
  if (!file) return null
  if (!IMAGE_TYPES.includes(file.type)) return 'Dozvoljene su samo slike JPG, PNG ili WEBP.'
  if (file.size > MAX_IMAGE_BYTES) return 'Slika može imati najviše 2 MB.'
  return null
}

const text = (value, max) => required(value) || maxLength(value, max)

export function validate(form) {
  return collectErrors({
    name: text(form.name, 120),
    latitude: required(form.latitude) || numberInRange(form.latitude, -90, 90),
    longitude: required(form.longitude) || numberInRange(form.longitude, -180, 180),
    water_type: required(form.water_type),
    fish: checkFish(form.fish),
    ...Object.fromEntries(TEXT_FIELDS.map((field) => [field.name, text(form[field.name], field.max)])),
    difficulty: required(form.difficulty),
    recommended_anglers: required(form.recommended_anglers) || checkAnglers(form.recommended_anglers),
    equipment: text(form.equipment, 2000),
    technique: text(form.technique, 2000),
  })
}

// Vrednosti forme → JSON telo za POST/PATCH /api/locations
export function toPayload(form) {
  const payload = {
    name: form.name.trim(),
    latitude: Number(form.latitude),
    longitude: Number(form.longitude),
    water_type: form.water_type,
    fish_species: parseFish(form.fish),
    difficulty: form.difficulty,
    recommended_anglers: Number(form.recommended_anglers),
    equipment: form.equipment.trim(),
    technique: form.technique.trim(),
  }
  for (const field of TEXT_FIELDS) payload[field.name] = form[field.name].trim()
  for (const tag of Object.keys(TAGS)) payload[tag] = form[tag]
  return payload
}

// Greške servera dolaze po imenima polja API-ja; lista riba je kod nas polje "fish".
export function serverFieldErrors(fields) {
  const { fish_species: fish, ...rest } = fields
  return fish ? { ...rest, fish } : rest
}
