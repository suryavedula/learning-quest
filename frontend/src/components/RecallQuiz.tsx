import { useState } from 'react'
import { api, type RecallQ, type RecallResult } from '../api'

export default function RecallQuiz({ items }: { items: RecallQ[] }) {
  const [answers, setAnswers] = useState<Record<number, string>>({})
  const [results, setResults] = useState<Record<number, RecallResult>>({})
  if (items.length === 0) return null
  return (
    <section className="card recall">
      <h2>Warm-up: recall from memory</h2>
      <p className="muted">No notes. Answer first, then check.</p>
      {items.map((q) => (
        <div key={q.id} className="recall-item">
          <p className="question">{q.question}</p>
          {results[q.id] ? (
            <p className={`rating ${results[q.id].rating ?? ''}`}>
              {results[q.id].rating === 'clear' ? 'Clear. See you later on this one.' : results[q.id].follow_up ?? 'Saved. It comes back tomorrow.'}
            </p>
          ) : (
            <form
              onSubmit={async (e) => {
                e.preventDefault()
                const r = await api.answerRecall(q.id, answers[q.id] ?? '')
                setResults((s) => ({ ...s, [q.id]: r }))
              }}
            >
              <textarea aria-label={`Answer: ${q.concept}`} value={answers[q.id] ?? ''}
                onChange={(e) => setAnswers((s) => ({ ...s, [q.id]: e.target.value }))} rows={3} />
              <button type="submit" disabled={!(answers[q.id] ?? '').trim()}>Check</button>
            </form>
          )}
        </div>
      ))}
    </section>
  )
}
