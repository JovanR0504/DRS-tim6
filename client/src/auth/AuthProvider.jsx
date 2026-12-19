import { useCallback, useEffect, useMemo, useState } from 'react'
import { api, getToken, setToken, setUnauthorizedHandler } from '../api/client.js'
import { AuthContext } from './AuthContext.js'

// U localStorage čuvamo samo token. Korisnika (i njegovu ulogu) uvek čitamo
// sa servera preko /api/auth/me, jer admin može da promeni ulogu ili obriše nalog.
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // Dok proveravamo sačuvani token, ne znamo da li je korisnik prijavljen,
  // pa zaštićene rute čekaju umesto da odmah preusmere na prijavu.
  const [loading, setLoading] = useState(() => Boolean(getToken()))

  const clearSession = useCallback(() => {
    setToken(null)
    setUser(null)
  }, [])

  // Na 401 (token istekao, odjavljen, nalog obrisan) API klijent zove ovo.
  // ProtectedRoute zatim sam preusmeri na /login jer user postaje null.
  useEffect(() => {
    setUnauthorizedHandler(clearSession)
  }, [clearSession])

  const refreshUser = useCallback(async () => {
    const data = await api.get('/api/auth/me')
    setUser(data.user)
    return data.user
  }, [])

  // Pri učitavanju stranice: ako postoji sačuvan token, proveri ga.
  // (Neispravan token: 401 već poziva clearSession preko API klijenta.)
  useEffect(() => {
    async function checkSavedToken() {
      try {
        await refreshUser()
      } catch {
        // Server nedostupan: korisnik ostaje neprijavljen dok ne osveži stranicu
        // (token ne brišemo, jer je možda i dalje ispravan)
      }
      setLoading(false)
    }
    if (getToken()) checkSavedToken()
  }, [refreshUser])

  const login = useCallback(async (email, password) => {
    const data = await api.post('/api/auth/login', { email, password })
    setToken(data.access_token)
    setUser(data.user)
    return data.user
  }, [])

  const logout = useCallback(async () => {
    try {
      // Server stavlja token na crnu listu u Redis-u
      await api.post('/api/auth/logout')
    } catch {
      // I ako server ne odgovori, lokalno brišemo sesiju
    }
    clearSession()
  }, [clearSession])

  const value = useMemo(
    () => ({ user, loading, login, logout, refreshUser, setUser }),
    [user, loading, login, logout, refreshUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
