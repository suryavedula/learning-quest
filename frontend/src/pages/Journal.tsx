import { useEffect, useState } from 'react'
import { api, type JournalEntry } from '../api'

export default function Journal() {
  const [entries, setEntries] = useState<JournalEntry[] | null>(null)
  const [q, setQ] = useState('')
  useEffect(() => { api.journal().then(setEntries) }, [])
  return (
    <main>
      <form className="row card" onSubmit={async (e) => { e.preventDefault(); setEntries(await api.journal(q.trim())) }}>
        <label style={{ flex: 1 }}>Search<input value={q} onChange={(e) => setQ(e.target.value)} /></label>
        <button type="submit">Search</button>
      </form>
      {!entries ? <p className="muted">Loading…</p> : entries.length === 0 ? (
        <p className="muted">Nothing yet. Every explanation you write lands here as your revision notes.</p>
      ) : entries.map((e) => (
        <article key={e.id} className="card">
          <div className="row"><h3>{e.title}</h3><span className="muted">{e.day}</span></div>
          <p style={{ whiteSpace: 'pre-wrap' }}>{e.explanation}</p>
          {e.rating === 'clear' && <span className="badge">clear</span>}
        </article>
      ))}
    </main>
  )
}
