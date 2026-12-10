import { useEffect, useState } from 'react'
import Login from './pages/Login'
import Today from './pages/Today'

export default function App() {
  const [authed, setAuthed] = useState<boolean | null>(null)

  useEffect(() => {
    fetch('/api/me', { credentials: 'same-origin' })
      .then((r) => setAuthed(r.ok))
      .catch(() => setAuthed(false))
  }, [])

  if (authed === null) return <p className="muted">Loading…</p>
  if (!authed) return <Login onLogin={() => setAuthed(true)} />
  return <Today />
}
