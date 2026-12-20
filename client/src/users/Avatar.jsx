import { imageUrl } from '../config.js'

// Slika profila, ili inicijali ako je korisnik nije postavio.
export default function Avatar({ user, large = false }) {
  const className = large ? 'avatar avatar-large' : 'avatar'
  if (user.profile_image) {
    return <img src={imageUrl(user.profile_image)} alt="" className={className} />
  }
  return (
    <span className={className} aria-hidden="true">
      {user.first_name[0]}
      {user.last_name[0]}
    </span>
  )
}
