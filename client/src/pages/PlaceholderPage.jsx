// Privremena stranica: ruta postoji (i zaštićena je), a sadržaj pravi član tima
// iz docs/podela-rada.md. Kada stranica bude gotova, u App.jsx zameni
// <PlaceholderPage .../> pravom komponentom i obriši ovaj fajl kad više ne treba.
export default function PlaceholderPage({ title, owner }) {
  return (
    <section>
      <h1>{title}</h1>
      <p className="muted">Stranica je u izradi (član {owner}).</p>
    </section>
  )
}
