import { API_URL } from '../config.js'

// Jedino mesto gde klijent priča sa Engine-om preko REST-a.
// Stranice pozivaju api.get/post/... i ne brinu o tokenu, JSON-u i formatu grešaka.

const TOKEN_KEY = 'access_token'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

// Greška sa servera u jednom obliku: status, poruka za korisnika i greške po poljima.
// Engine uvek vraća {"error": "..."} i ponekad {"fields": {"email": "..."}}.
export class ApiError extends Error {
  constructor(status, message, fields = {}) {
    super(message)
    this.status = status
    this.fields = fields
  }
}

// AuthContext ovde postavlja šta se radi kada server kaže 401
// (token istekao, korisnik odjavljen ili obrisan): brišemo sesiju.
let onUnauthorized = () => {}
export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler
}

async function request(method, path, body) {
  const headers = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  // FormData (slike) šaljemo kakav jeste: pregledač sam postavlja
  // Content-Type sa "boundary" delom, pa ga ne smemo postaviti ručno.
  let payload
  if (body instanceof FormData) {
    payload = body
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }

  let response
  try {
    response = await fetch(API_URL + path, { method, headers, body: payload })
  } catch {
    // fetch baca grešku samo kada server uopšte nije odgovorio (ugašen, mreža, CORS)
    throw new ApiError(0, 'Server trenutno nije dostupan. Pokušaj ponovo kasnije.')
  }

  const isJson = response.headers.get('Content-Type')?.includes('application/json')
  const data = isJson ? await response.json() : null

  if (!response.ok) {
    // 401 sa tokenom znači da sesija više ne važi. Bez tokena (npr. pogrešna
    // lozinka na prijavi) to je obična greška koju stranica prikazuje.
    if (response.status === 401 && token) onUnauthorized()
    throw new ApiError(
      response.status,
      data?.error || defaultMessage(response.status),
      data?.fields || {},
    )
  }
  return data
}

function defaultMessage(status) {
  if (status === 413) return 'Fajl je prevelik.'
  if (status === 404) return 'Traženi podatak ne postoji.'
  if (status >= 500) return 'Greška na serveru. Pokušaj ponovo kasnije.'
  return 'Zahtev nije uspeo.'
}

export const api = {
  get: (path) => request('GET', path),
  post: (path, body) => request('POST', path, body),
  put: (path, body) => request('PUT', path, body),
  patch: (path, body) => request('PATCH', path, body),
  delete: (path) => request('DELETE', path),
}
