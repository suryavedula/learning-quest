import { useEffect, useState } from 'react'
import { api, type RecallQ, type Today as TodayT } from '../api'
import MissionCard from '../components/MissionCard'
import RecallQuiz from '../components/RecallQuiz'

const LABELS: Record<string, string> = {
  learn: 'Learn', move: 'Move', build: 'Build', interview: 'Interview', video: 'Teach it (video)',
  explain: 'Explain', afternoon: 'Afternoon bonus',
}

export default function Today() {
  const [today, setToday] = useState<TodayT | null>(null)
  const [recall, setRecall] = useState<RecallQ[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.today().then(setToday).catch((e: Error) => setError(e.message))
    api.recall().then(setRecall).catch(() => setRecall([]))  // quiz is optional; never block Today
  }, [])

  if (error) return <p className="error">{error}</p>
  if (!today) return <p className="muted">Loading…</p>

  return (
    <main>
      <header className="card stats">
        <div><strong>{today.level.name}</strong> · {today.xp.toLocaleString('en-US')} XP</div>
        <progress max={today.level.size} value={today.level.into} aria-label="Level progress" />
        <div className="row">
          <span>🔥 Streak: {today.streak} days</span>
          <span>This week: {today.week.done} / {today.week.target} missions</span>
        </div>
      </header>

      {today.fresh_start && <p className="card fresh">Fresh start today</p>}
      {today.alerts.map((a) => <p key={a} className="card alert">Heads up: {a}</p>)}

      {today.is_weekend ? (
        <section className="card"><h2>Rest day</h2><p>Weekends never break your streak. Enjoy it.</p></section>
      ) : (
        <>
          <RecallQuiz items={recall} />
          <section className="schedule">
            {today.schedule.map((s) => (
              <article key={s.block} className={`card slot ${s.block}`}>
                <div className="slot-head">
                  <span className="time">{s.start}</span>
                  <h3>{LABELS[s.block] ?? s.block}</h3>
                </div>
                {s.mission && <MissionCard mission={s.mission} onUpdate={setToday} />}
                {s.block === 'move' && (
                  today.move_done ? <p className="status">✓ Moved today (+30 XP)</p> : (
                    <>
                      <p className="why">Mandatory: walk, run or a bodyweight circuit. Your streak needs it.</p>
                      <button className="primary" onClick={async () => setToday(await api.move())}>I moved</button>
                    </>
                  )
                )}
                {s.block === 'explain' && <p className="why">Write your 3 sentences for each mission above, then you are done for the day.</p>}
              </article>
            ))}
          </section>
        </>
      )}
    </main>
  )
}
