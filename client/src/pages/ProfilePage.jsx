import { useEffect } from 'react'
import { useAuth } from '../auth/AuthContext.js'
import { ROLES, ROLE_LABELS } from '../auth/roles.js'
import AuthorRequestPanel from '../users/AuthorRequestPanel.jsx'
import Avatar from '../users/Avatar.jsx'
import PasswordForm from '../users/PasswordForm.jsx'
import ProfileForm from '../users/ProfileForm.jsx'
import ProfileImageForm from '../users/ProfileImageForm.jsx'
import './UserPages.css'

// Moj profil: slika, podaci, lozinka i (za ribolovca) zahtev za ulogu autora.
// Svaki deo je posebna forma, jer ga Engine prima na posebnoj ruti (docs/profil-api.md).
export default function ProfilePage() {
  const { user, refreshUser } = useAuth()

  // Admin je možda u međuvremenu odobrio zahtev: osvežavamo ulogu bez nove prijave.
  useEffect(() => {
    refreshUser().catch(() => {}) // ako ne uspe, ostaju podaci koje već imamo
  }, [refreshUser])

  return (
    <section className="profile-page">
      <div className="profile-header">
        <Avatar user={user} large />
        <div>
          <h1>{user.first_name} {user.last_name}</h1>
          <p className="muted">{ROLE_LABELS[user.role]} · {user.email}</p>
        </div>
      </div>

      {user.role === ROLES.FISHERMAN && <AuthorRequestPanel />}
      <ProfileImageForm />
      <ProfileForm />
      <PasswordForm />
    </section>
  )
}
