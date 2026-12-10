import { useEffect, useState } from 'react'
import Nav, { type Tab } from './components/Nav'
import Journal from './pages/Journal'
import Login from './pages/Login'
import Map from './pages/Map'
import Skills from './pages/Skills'
import Today from './pages/Today'

export default function App() {
  const [authed, setAuthed] = useState<boolean | null>(null)
  const [tab, setTab] = useState<Tab>('today')

  useEffect(() => {
    fetch('/api/me', { credentials: 'same-origin' })
      .then((r) => setAuthed(r.ok))
      .catch(() => setAuthed(false))
  }, [])

  if (authed === null) return <p className="muted">Loading…</p>
  if (!authed) return <Login onLogin={() => setAuthed(true)} />
  return (
    <>
      {tab === 'today' && <Today />}
      {tab === 'map' && <Map />}
      {tab === 'skills' && <Skills />}
      {tab === 'journal' && <Journal />}
      <Nav tab={tab} onTab={setTab} />
    </>
  )
}
