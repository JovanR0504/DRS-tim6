import { Link } from 'react-router-dom'

export default function ForbiddenPage() {
  return (
    <section>
      <h1>Nemaš pravo pristupa</h1>
      <p>Ova stranica nije dostupna za tvoju ulogu.</p>
      <Link to="/">Nazad na početnu</Link>
    </section>
  )
}
