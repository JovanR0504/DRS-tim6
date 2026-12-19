import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from './AuthContext.js'
import ForbiddenPage from '../pages/ForbiddenPage.jsx'

// Pušta dalje samo prijavljene korisnike, i ako je dat spisak uloga, samo te uloge.
// Upotreba u App.jsx:
//   <Route element={<ProtectedRoute roles={[ROLES.ADMIN]} />}> ...rute... </Route>
// Ovo je samo za korisnički doživljaj: pravu zaštitu radi Engine (401/403).
export default function ProtectedRoute({ roles }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) return <p className="muted">Učitavanje...</p>

  if (!user) {
    // Pamtimo gde je korisnik krenuo, da ga stranica za prijavu vrati tamo
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  if (roles && !roles.includes(user.role)) return <ForbiddenPage />

  return <Outlet />
}
