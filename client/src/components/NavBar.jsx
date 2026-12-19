import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.js'
import { ROLES, ROLE_LABELS } from '../auth/roles.js'

// Linkovi zavise od uloge. Ovo samo krije dugmad koja korisniku ne trebaju;
// pristup i dalje proveravaju ProtectedRoute i Engine.
export default function NavBar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/login')
  }

  return (
    <header className="navbar">
      <Link to="/" className="brand">🎣 Ribolov</Link>

      <nav className="nav-links">
        <NavLink to="/locations" end>Lokacije</NavLink>
        {user?.role === ROLES.AUTHOR && <NavLink to="/locations/new">Nova lokacija</NavLink>}
        {user?.role === ROLES.ADMIN && (
          <>
            <NavLink to="/admin/users">Korisnici</NavLink>
            <NavLink to="/admin/author-requests">Zahtevi za autora</NavLink>
          </>
        )}
      </nav>

      <div className="nav-user">
        {user ? (
          <>
            <NavLink to="/profile">
              {user.first_name} {user.last_name}
            </NavLink>
            <span className="badge">{ROLE_LABELS[user.role]}</span>
            <button type="button" className="btn-secondary" onClick={handleLogout}>
              Odjava
            </button>
          </>
        ) : (
          <>
            <NavLink to="/login">Prijava</NavLink>
            <NavLink to="/register">Registracija</NavLink>
          </>
        )}
      </div>
    </header>
  )
}
