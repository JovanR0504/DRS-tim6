import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import ProtectedRoute from './auth/ProtectedRoute.jsx'
import { ROLES } from './auth/roles.js'
import AdminAuthorRequestsPage from './pages/AdminAuthorRequestsPage.jsx'
import AdminUsersPage from './pages/AdminUsersPage.jsx'
import LocationDetailPage from './pages/LocationDetailPage.jsx'
import LocationFormPage from './pages/LocationFormPage.jsx'
import LocationListPage from './pages/LocationListPage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import ProfilePage from './pages/ProfilePage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'

// Sve rute aplikacije na jednom mestu.
// Nova stranica: napravi komponentu u src/pages/ i dodaj rutu ovde (dok nije gotova,
// može privremeno <PlaceholderPage title="..." owner="..." />).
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
          <Route path="profile" element={<ProfilePage />} />
        </Route>

        {/* Samo autor (izmenu tuđe lokacije odbija Engine sa 403) */}
        <Route element={<ProtectedRoute roles={[ROLES.AUTHOR]} />}>
          {/* Različit key: bez njega React pri prelasku sa izmene na novu lokaciju (i obrnuto)
              zadržava stanje iste komponente, pa forma ostane popunjena starim podacima. */}
          <Route path="locations/new" element={<LocationFormPage key="new" />} />
          <Route path="locations/:id/edit" element={<LocationFormPage key="edit" />} />
        </Route>

        {/* Samo administrator */}
        <Route path="admin" element={<ProtectedRoute roles={[ROLES.ADMIN]} />}>
          <Route path="users" element={<AdminUsersPage />} />
          <Route path="author-requests" element={<AdminAuthorRequestsPage />} />
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
