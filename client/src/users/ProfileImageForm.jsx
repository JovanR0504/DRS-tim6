import { useState } from 'react'
import { api, ApiError } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.js'
import FormField from '../components/FormField.jsx'
import { checkImage } from '../locations/locationForm.js'

// Slika profila (PUT /api/users/me/image). Šalje se čim korisnik izabere fajl.
export default function ProfileImageForm() {
  const { user, setUser } = useAuth()
  const [error, setError] = useState(null)
  const [message, setMessage] = useState('')
  const [uploading, setUploading] = useState(false)

  async function handleChange(event) {
    const input = event.target
    const file = input.files[0]
    if (!file) return
    setMessage('')
    const found = checkImage(file)
    setError(found)

    if (!found) {
      const body = new FormData()
      body.append('image', file)
      setUploading(true)
      try {
        const data = await api.put('/api/users/me/image', body)
        setUser(data.user)
        setMessage('Slika je sačuvana.')
      } catch (err) {
        if (!(err instanceof ApiError)) throw err
        setError(err.message)
      }
      setUploading(false)
    }
    // Bez ovoga pregledač ne javlja promenu kada se ponovo izabere isti fajl.
    input.value = ''
  }

  return (
    <div className="card profile-panel">
      <h2>Slika profila</h2>
      <FormField
        id="profile_image"
        label={`${user.profile_image ? 'Zameni sliku' : 'Dodaj sliku'} (JPG, PNG ili WEBP, do 2 MB)`}
        error={error}
      >
        <input
          id="profile_image"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          disabled={uploading}
          onChange={handleChange}
        />
      </FormField>
      {uploading && <p className="muted">Slanje slike...</p>}
      {message && <p className="alert alert-success" role="status">{message}</p>}
    </div>
  )
}
