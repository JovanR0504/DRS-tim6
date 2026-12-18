// Adresa Engine-a. Vite ubacuje VITE_* promenljive u kod pri pokretanju/build-u
// (iz client/.env lokalno, ili iz build argumenta u Docker-u).
export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:5000').replace(/\/$/, '')

// Engine vraća putanju slike (npr. "/api/uploads/profiles/ab12.jpg") ili null.
// Ispred putanje dodajemo adresu Engine-a, jer klijent i Engine nisu na istoj adresi.
export function imageUrl(path) {
  return path ? API_URL + path : null
}
