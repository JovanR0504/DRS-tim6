import { createContext, useContext } from 'react'

// Deljeno stanje prijave. Vrednost postavlja AuthProvider (AuthProvider.jsx).
export const AuthContext = createContext(null)

// Upotreba u bilo kojoj komponenti:
//   const { user, login, logout, refreshUser, setUser } = useAuth()
export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth mora biti unutar <AuthProvider>')
  return context
}
