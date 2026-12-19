// Nazivi na srpskom za vrednosti koje šalje Engine.
// Iste vrednosti kao WaterType i Difficulty u engine/app/models/location.py.

export const WATER_TYPES = {
  river: 'Reka',
  lake: 'Jezero',
  canal: 'Kanal',
  sea: 'More',
  gravel_pit: 'Šljunčara',
  other: 'Ostalo',
}

export const DIFFICULTIES = {
  beginner: 'Početnik',
  intermediate: 'Srednji',
  advanced: 'Napredni',
}

// Dodatne oznake lokacije: polje u odgovoru → natpis
export const TAGS = {
  night_fishing: 'Noćni ribolov',
  free: 'Besplatno',
  kid_friendly: 'Pogodno za decu',
  permit_required: 'Potrebna dozvola',
}

// Prosek ocena za prikaz: "4.33 ★ (3)" ili "Nema ocena"
export function formatRating(average, count) {
  if (average === null || average === undefined) return 'Nema ocena'
  return `${average.toFixed(2)} ★ (${count})`
}
