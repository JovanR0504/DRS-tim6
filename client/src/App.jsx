import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import ProtectedRoute from './auth/ProtectedRoute.jsx'
import { ROLES } from './auth/roles.js'
import LocationDetailPage from './pages/LocationDetailPage.jsx'
import LocationListPage from './pages/LocationListPage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import PlaceholderPage from './pages/PlaceholderPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'

// Sve rute aplikacije na jednom mestu.
// Nova stranica: napravi komponentu u src/pages/ i zameni odgovarajući PlaceholderPage.
export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Navigate to="/locations" replace />} />

        {/* Javne stranice (i neprijavljeni) */}
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route path="locations" element={<LocationListPage />} />
        <Route path="locations/:id" element={<LocationDetailPage />} />

        {/* Bilo koji prijavljen korisnik */}
        <Route element={<ProtectedRoute />}>
          <Route path="profile" element={<PlaceholderPage title="Moj profil" owner="B" />} />
        </Route>

        {/* Samo autor (izmenu tuđe lokacije odbija Engine sa 403) */}
        <Route element={<ProtectedRoute roles={[ROLES.AUTHOR]} />}>
          <Route path="locations/new" element={<PlaceholderPage title="Nova lokacija" owner="C" />} />
          <Route path="locations/:id/edit" element={<PlaceholderPage title="Izmena lokacije" owner="C" />} />
        </Route>

        {/* Samo administrator */}
        <Route path="admin" element={<ProtectedRoute roles={[ROLES.ADMIN]} />}>
          <Route path="users" element={<PlaceholderPage title="Korisnici" owner="B" />} />
          <Route path="author-requests" element={<PlaceholderPage title="Zahtevi za autora" owner="B" />} />
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
