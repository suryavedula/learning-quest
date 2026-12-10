import { useState } from 'react'
import { api, type Mission, type Today, type VideoState } from '../api'

type Props = { mission: Mission; onUpdate: (t: Today) => void }

export default function MissionCard({ mission, onUpdate }: Props) {
  const [open, setOpen] = useState(false)
  const [what, setWhat] = useState('')
  const [why, setWhy] = useState('')
  const [where, setWhere] = useState('')
  const [smaller, setSmaller] = useState<string | null>(null)
  const [followUp, setFollowUp] = useState<string | null>(null)
  const [outline, setOutline] = useState<{ outline: string[]; followups: string[] } | null>(null)
  const done = mission.status === 'done'

  if (mission.block === 'video') {
    const v = mission.video ?? { scripted: false, recorded: false, published: false }
    const step = async (s: keyof VideoState) => onUpdate(await api.videoStep(mission.id, s))
    return (
      <div className="mission">
        <p className="title">{mission.title}</p>
        <p className="why">{mission.why}</p>
        {outline ? (
          <div className="outline">
            <ol>{outline.outline.map((o) => <li key={o}>{o}</li>)}</ol>
            <p className="muted">Interviewer will ask:</p>
            <ul>{outline.followups.map((o) => <li key={o}>{o}</li>)}</ul>
          </div>
        ) : (
          <button onClick={async () => setOutline(await api.videoOutline(mission.id))}>Get outline</button>
        )}
        <div className="row">
          {(['scripted', 'recorded', 'published'] as const).map((s) => (
            <button key={s} disabled={v[s]} onClick={() => step(s)}>{v[s] ? `✓ ${s}` : `Mark ${s}`}</button>
          ))}
        </div>
      </div>
    )
  }

  const save = async (e: React.FormEvent) => {
    e.preventDefault()
    const text = `What: ${what.trim()}\nWhy: ${why.trim()}\nWhere: ${where.trim()}`
    const t = await api.complete(mission.id, text)
    setFollowUp(t.coach?.rating === 'fuzzy' ? t.coach.follow_up : null)
    setOpen(false)
    onUpdate(t)
  }

  return (
    <div className={`mission ${mission.status}`}>
      <p className="title">
        {mission.url ? <a href={mission.url} target="_blank" rel="noreferrer">{mission.title}</a> : mission.title}
      </p>
      <p className="why">{mission.why}</p>
      {smaller && <p className="smaller">Smaller version: {smaller}</p>}
      {followUp && <p className="followup">{followUp}</p>}
      {done ? (
        <p className="status">✓ Done{mission.rating === 'clear' ? ' · clear explanation' : ''}</p>
      ) : open ? (
        <form onSubmit={save} className="explain">
          <label>What is it?<textarea value={what} onChange={(e) => setWhat(e.target.value)} rows={2} /></label>
          <label>Why does it matter?<textarea value={why} onChange={(e) => setWhy(e.target.value)} rows={2} /></label>
          <label>Where would I use it at work?<textarea value={where} onChange={(e) => setWhere(e.target.value)} rows={2} /></label>
          <div className="row">
            <button type="submit" disabled={!what.trim() || !why.trim() || !where.trim()}>Save +75 XP</button>
            <button type="button" onClick={async () => { onUpdate(await api.complete(mission.id)); setOpen(false) }}>
              Done without notes
            </button>
          </div>
        </form>
      ) : (
        <div className="row">
          <button className="primary" onClick={() => setOpen(true)}>Complete</button>
          <button onClick={async () => setSmaller((await api.smaller(mission.id, 10)).task)}>Smaller version</button>
          {mission.status !== 'skipped' && <button onClick={async () => onUpdate(await api.skip(mission.id))}>Skip today</button>}
        </div>
      )}
    </div>
  )
}
