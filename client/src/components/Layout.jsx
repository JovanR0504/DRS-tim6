import { Outlet } from 'react-router-dom'
import NavBar from './NavBar.jsx'

// Okvir svake stranice: navigacija gore, sadržaj stranice (Outlet) ispod.
export default function Layout() {
  return (
    <>
      <NavBar />
      <main className="container">
        <Outlet />
      </main>
    </>
  )
}
