import { vi } from 'vitest'

type Route = { method?: string; path: string | RegExp; body: unknown; status?: number }

export function mockFetch(routes: Route[]) {
  const calls: { method: string; path: string; body: unknown }[] = []
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const path = typeof input === 'string' ? input : input.toString()
    const method = (init?.method ?? 'GET').toUpperCase()
    calls.push({ method, path, body: init?.body ? JSON.parse(String(init.body)) : undefined })
    const r = [...routes].reverse().find(
      (x) => (x.method ?? 'GET') === method && (typeof x.path === 'string' ? x.path === path : x.path.test(path)),
    )
    if (!r) return new Response('not found', { status: 404 })
    return new Response(JSON.stringify(r.body), { status: r.status ?? 200, headers: { 'Content-Type': 'application/json' } })
  })
  vi.stubGlobal('fetch', fn)
  return calls
}

export const weekday = (over: Record<string, unknown> = {}) => ({
  date: '2026-12-10', is_weekend: false, move_done: false, streak: 6, xp: 1240,
  level: { name: 'Practitioner', into: 240, size: 1000 }, week: { done: 9, target: 15 },
  afternoon_unlocked: false, alerts: ['Practical DevSecOps: lab window unknown. Check it before opening any labs.'],
  fresh_start: false,
  schedule: [
    { block: 'learn', start: '06:30', end: '07:30', mission: { id: 1, block: 'learn', title: 'Beyond Evals: Week 1', why: 'Evals is your biggest gap.', status: 'planned', explanation: null, rating: null, url: 'https://maven.com', video: null } },
    { block: 'move', start: '07:30', end: '08:00', mission: null },
    { block: 'build', start: '08:15', end: '09:15', mission: { id: 2, block: 'build', title: 'Eval harness', why: 'Hands-on.', status: 'planned', explanation: null, rating: null, url: null, video: null } },
    { block: 'interview', start: '09:30', end: '10:15', mission: { id: 3, block: 'interview', title: 'HelloInterview: fraud', why: 'Classic bank question.', status: 'planned', explanation: null, rating: null, url: null, video: null } },
    { block: 'explain', start: '10:15', end: '10:30', mission: null },
  ],
  ...over,
})
