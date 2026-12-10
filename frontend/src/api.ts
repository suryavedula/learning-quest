export class AuthError extends Error {}

export type VideoState = { scripted: boolean; recorded: boolean; published: boolean }
export type Mission = {
  id: number; block: string; title: string; why: string; status: 'planned' | 'done' | 'skipped'
  explanation: string | null; rating: 'clear' | 'fuzzy' | null; url: string | null; video: VideoState | null
}
export type Slot = { block: string; start: string; end: string; mission: Mission | null }
export type Today = {
  date: string; is_weekend: boolean; move_done: boolean; streak: number; xp: number
  level: { name: string; into: number; size: number }; week: { done: number; target: number }
  afternoon_unlocked: boolean; alerts: string[]; fresh_start: boolean; schedule: Slot[]
  coach?: { rating: 'clear' | 'fuzzy' | null; follow_up: string | null } | null
}
export type RecallQ = { id: number; concept: string; question: string }
export type RecallResult = { rating: 'clear' | 'fuzzy' | null; follow_up: string | null; next_due: string | null; retired: boolean }
export type Course = {
  id: number; name: string; platform: string; url: string | null; access: string; expires_on: string | null
  price: string | null; verdict: string; blocks: string[]; skills: string[]; value: number
  effort_minutes: number; progress_pct: number; next_lesson: string | null; notes: string | null
}
export type Skill = { skill: string; done: number; target: number }
export type JournalEntry = { id: number; day: string; title: string; explanation: string; rating: string | null }
export type Review = { summary: string; renewals: { course: string; expires_on: string; suggestion: string }[] }

async function call<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const res = await fetch(path, {
    method,
    credentials: 'same-origin',
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (res.status === 401) throw new AuthError('Not logged in')
  if (!res.ok) throw new Error(`${method} ${path} failed (${res.status})`)
  return (await res.json()) as T
}

export const api = {
  login: (password: string) => call<{ ok: boolean }>('/api/login', 'POST', { password }),
  logout: () => call<{ ok: boolean }>('/api/logout', 'POST'),
  today: () => call<Today>('/api/today'),
  complete: (id: number, explanation?: string) =>
    call<Today>(`/api/missions/${id}/complete`, 'POST', explanation ? { explanation } : {}),
  skip: (id: number) => call<Today>(`/api/missions/${id}/skip`, 'POST'),
  smaller: (id: number, minutes: number) => call<{ task: string }>(`/api/missions/${id}/smaller`, 'POST', { minutes }),
  move: () => call<Today>('/api/move/complete', 'POST'),
  agency: (answer: string) => call<Today>('/api/agency', 'POST', { answer }),
  recall: () => call<RecallQ[]>('/api/recall'),
  answerRecall: (id: number, answer: string) => call<RecallResult>(`/api/recall/${id}`, 'POST', { answer }),
  videoStep: (id: number, step: keyof VideoState) => call<Today>(`/api/missions/${id}/video`, 'POST', { step }),
  videoOutline: (id: number) => call<{ outline: string[]; followups: string[] }>(`/api/missions/${id}/video-outline`),
  courses: () => call<Course[]>('/api/courses'),
  patchCourse: (id: number, patch: Partial<Course>) => call<Course>(`/api/courses/${id}`, 'PATCH', patch),
  skills: () => call<Skill[]>('/api/skills'),
  journal: (q = '') => call<JournalEntry[]>(`/api/journal${q ? `?q=${encodeURIComponent(q)}` : ''}`),
  review: () => call<Review>('/api/review/weekly'),
}
