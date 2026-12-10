import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { mockFetch, weekday } from '../test-utils'
import Today from './Today'

describe('Today', () => {
  it('renders five blocks on a weekday', async () => {
    mockFetch([{ path: '/api/today', body: weekday() }, { path: '/api/recall', body: [] }])
    render(<Today />)
    for (const label of ['Learn', 'Move', 'Build', 'Interview', 'Explain']) {
      expect(await screen.findByText(label)).toBeInTheDocument()
    }
    expect(screen.getByText('06:30')).toBeInTheDocument()
    expect(screen.getByText('Evals is your biggest gap.')).toBeInTheDocument()
    expect(screen.getByText(/1,240 XP/)).toBeInTheDocument()
    expect(screen.getByText(/lab window unknown/)).toBeInTheDocument()
  })

  it('shows rest day on weekend', async () => {
    mockFetch([{ path: '/api/today', body: weekday({ is_weekend: true, schedule: [] }) }, { path: '/api/recall', body: [] }])
    render(<Today />)
    expect(await screen.findByText(/Rest day/)).toBeInTheDocument()
    expect(screen.queryByText('Learn')).not.toBeInTheDocument()
  })

  it('shows fresh start instead of guilt', async () => {
    mockFetch([{ path: '/api/today', body: weekday({ fresh_start: true }) }, { path: '/api/recall', body: [] }])
    render(<Today />)
    expect(await screen.findByText('Fresh start today')).toBeInTheDocument()
  })

  it('complete posts explanation and updates XP', async () => {
    const calls = mockFetch([
      { path: '/api/today', body: weekday() },
      { path: '/api/recall', body: [] },
      { method: 'POST', path: '/api/missions/1/complete', body: { ...weekday({ xp: 1340 }), coach: { rating: 'fuzzy', follow_up: 'Why not accuracy?' } } },
    ])
    render(<Today />)
    const user = userEvent.setup()
    await user.click((await screen.findAllByRole('button', { name: 'Complete' }))[0])
    await user.type(screen.getByLabelText('What is it?'), 'A way to measure')
    await user.type(screen.getByLabelText('Why does it matter?'), 'Trust')
    await user.type(screen.getByLabelText('Where would I use it at work?'), 'Fraud models')
    await user.click(screen.getByRole('button', { name: /Save/ }))
    await waitFor(() => expect(screen.getByText(/1,340 XP/)).toBeInTheDocument())
    const post = calls.find((c) => c.method === 'POST')!
    expect(post.body).toEqual({ explanation: 'What: A way to measure\nWhy: Trust\nWhere: Fraud models' })
    expect(screen.getByText('Why not accuracy?')).toBeInTheDocument()
  })

  it('recall quiz shown before schedule when items due', async () => {
    mockFetch([
      { path: '/api/today', body: weekday() },
      { path: '/api/recall', body: [{ id: 9, concept: 'LoRA', question: 'What does LoRA freeze?' }] },
    ])
    render(<Today />)
    const quiz = await screen.findByText('What does LoRA freeze?')
    const schedule = screen.getByText('Learn')
    expect(quiz.compareDocumentPosition(schedule) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  })

  it('shows missions even when the recall quiz fails to load', async () => {
    mockFetch([{ path: '/api/today', body: weekday() }, { path: '/api/recall', body: {}, status: 500 }])
    render(<Today />)
    expect(await screen.findByText('Learn')).toBeInTheDocument()
  })
})
