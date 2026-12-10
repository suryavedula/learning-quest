import { useEffect, useState } from 'react'
import { api, type Course } from '../api'

const GROUPS: [string, string][] = [
  ['focus', 'Focus now'], ['sprint', 'Sprint later'], ['dip', 'Dip in'],
  ['park', 'Park'], ['cancel', 'Cancel at renewal'], ['archive', 'Archive'],
]

function daysUntil(iso: string): number {
  const now = new Date()
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())
  const [y, m, d] = iso.split('-').map(Number)
  return Math.round((Date.UTC(y, m - 1, d) - today) / 86_400_000)
}

function CourseCard({ course, onSaved }: { course: Course; onSaved: (c: Course) => void }) {
  const [pct, setPct] = useState(String(course.progress_pct))
  const [lesson, setLesson] = useState(course.next_lesson ?? '')
  return (
    <article className="card">
      <div className="row">
        <h3>{course.url ? <a href={course.url} target="_blank" rel="noreferrer">{course.name}</a> : course.name}</h3>
        <span className="badge">{course.access.replace('_', ' ')}</span>
      </div>
      <p className="muted">{course.platform}{course.price ? ` · ${course.price}` : ''}</p>
      {course.expires_on && <p className="alert-text">Renews in {daysUntil(course.expires_on)} days</p>}
      <div className="bar"><div style={{ width: `${course.progress_pct}%` }} /></div>
      <p className="muted">{course.progress_pct}%</p>
      {course.notes && <p className="muted">{course.notes}</p>}
      <form
        className="row"
        onSubmit={async (e) => {
          e.preventDefault()
          const n = Math.max(0, Math.min(100, Number(pct) || 0))
          onSaved(await api.patchCourse(course.id, { progress_pct: n, next_lesson: lesson.trim() || null }))
        }}
      >
        <label>Progress %<input type="number" min={0} max={100} value={pct} onChange={(e) => setPct(e.target.value)} /></label>
        <label>Next lesson<input value={lesson} onChange={(e) => setLesson(e.target.value)} /></label>
        <button type="submit">Save</button>
      </form>
    </article>
  )
}

export default function Map() {
  const [courses, setCourses] = useState<Course[] | null>(null)
  useEffect(() => { api.courses().then(setCourses) }, [])
  if (!courses) return <p className="muted">Loading…</p>
  const replace = (c: Course) => setCourses((cs) => cs!.map((x) => (x.id === c.id ? c : x)))
  return (
    <main>
      {GROUPS.filter(([v]) => courses.some((c) => c.verdict === v)).map(([v, label]) => (
        <section key={v} className="verdict">
          <h2>{label}</h2>
          {courses.filter((c) => c.verdict === v).map((c) => <CourseCard key={c.id} course={c} onSaved={replace} />)}
        </section>
      ))}
    </main>
  )
}
