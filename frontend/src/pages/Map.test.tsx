import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Course } from '../api'
import { mockFetch } from '../test-utils'
import Journal from './Journal'
import Map from './Map'
import Skills from './Skills'

const course = (over: Partial<Course>): Course => ({
  id: 1, name: 'C', platform: 'P', url: null, access: 'lifetime', expires_on: null, price: null,
  verdict: 'focus', blocks: [], skills: [], value: 3, effort_minutes: 60, progress_pct: 0,
  next_lesson: null, notes: null, ...over,
})

describe('Map', () => {
  beforeEach(() => { vi.useFakeTimers({ toFake: ['Date'] }); vi.setSystemTime(new Date('2027-04-15T08:00:00+02:00')) })
  afterEach(() => vi.useRealTimers())

  it('groups by verdict in fixed order', async () => {
    mockFetch([{ path: '/api/courses', body: [
      course({ id: 1, name: 'Arch', verdict: 'archive' }),
      course({ id: 2, name: 'HI', verdict: 'focus' }),
      course({ id: 3, name: 'Sec', verdict: 'sprint' }),
    ] }])
    render(<Map />)
    await screen.findByText('HI')
    const headings = screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent)
    expect(headings).toEqual(['Focus now', 'Sprint later', 'Archive'])
  })

  it('shows days until renewal', async () => {
    mockFetch([{ path: '/api/courses', body: [course({ name: 'KK', access: 'yearly', expires_on: '2027-05-31' })] }])
    render(<Map />)
    expect(await screen.findByText('Renews in 46 days')).toBeInTheDocument()
  })

  it('edit progress patches course', async () => {
    vi.useRealTimers()
    const calls = mockFetch([
      { path: '/api/courses', body: [course({ id: 7, name: 'HI' })] },
      { method: 'PATCH', path: '/api/courses/7', body: course({ id: 7, name: 'HI', progress_pct: 40 }) },
    ])
    render(<Map />)
    const card = (await screen.findByText('HI')).closest('article')!
    const input = within(card).getByLabelText('Progress %')
    await userEvent.clear(input)
    await userEvent.type(input, '40')
    await userEvent.click(within(card).getByRole('button', { name: 'Save' }))
    expect(calls.find((c) => c.method === 'PATCH')!.body).toEqual({ progress_pct: 40, next_lesson: null })
    expect(await within(card).findByText('40%')).toBeInTheDocument()
  })
})

it('skills shows bars with counts', async () => {
  mockFetch([{ path: '/api/skills', body: [{ skill: 'evals', done: 4, target: 40 }] }])
  render(<Skills />)
  expect(await screen.findByText('Evals')).toBeInTheDocument()
  expect(screen.getByText('4 / 40')).toBeInTheDocument()
})

it('journal searches', async () => {
  const calls = mockFetch([
    { path: '/api/journal', body: [{ id: 1, day: '2026-12-09', title: 'LoRA', explanation: 'Low rank', rating: 'clear' }] },
    { path: '/api/journal?q=lora', body: [] },
  ])
  render(<Journal />)
  expect(await screen.findByText('LoRA')).toBeInTheDocument()
  await userEvent.type(screen.getByLabelText('Search'), 'lora')
  await userEvent.click(screen.getByRole('button', { name: 'Search' }))
  expect(calls.at(-1)!.path).toBe('/api/journal?q=lora')
})
