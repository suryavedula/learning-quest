import { useEffect, useState } from 'react'
import { api, type Review, type Skill } from '../api'

const NAMES: Record<string, string> = {
  ml_system_design: 'ML system design', evals: 'Evals', model_internals: 'Model internals',
  ai_security: 'AI security', mlops: 'MLOps', communication: 'Communication',
}

export default function Skills() {
  const [skills, setSkills] = useState<Skill[] | null>(null)
  const [review, setReview] = useState<Review | null>(null)
  useEffect(() => { api.skills().then(setSkills) }, [])
  if (!skills) return <p className="muted">Loading…</p>
  return (
    <main>
      <section className="card">
        <h2>Skill gaps</h2>
        {skills.map((s) => (
          <div key={s.skill} style={{ margin: '10px 0' }}>
            <div className="row"><span>{NAMES[s.skill] ?? s.skill}</span><span className="muted">{s.done} / {s.target}</span></div>
            <div className="bar"><div style={{ width: `${Math.min(100, (100 * s.done) / s.target)}%` }} /></div>
          </div>
        ))}
      </section>
      <section className="card">
        <h2>Weekly review</h2>
        {review ? (
          <>
            <p>{review.summary}</p>
            {review.renewals.map((r) => <p key={r.course} className="muted">{r.course} renews {r.expires_on}: {r.suggestion}</p>)}
          </>
        ) : (
          <button onClick={async () => setReview(await api.review())}>Run my weekly review</button>
        )}
      </section>
    </main>
  )
}
