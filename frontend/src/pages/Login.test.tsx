import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, it, vi } from 'vitest'
import { mockFetch } from '../test-utils'
import Login from './Login'

it('posts password and calls onLogin', async () => {
  const calls = mockFetch([{ method: 'POST', path: '/api/login', body: { ok: true } }])
  const onLogin = vi.fn()
  render(<Login onLogin={onLogin} />)
  await userEvent.type(screen.getByLabelText('Password'), 'pw')
  await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
  expect(calls[0].body).toEqual({ password: 'pw' })
  expect(onLogin).toHaveBeenCalled()
})

it('shows error on wrong password', async () => {
  mockFetch([{ method: 'POST', path: '/api/login', body: {}, status: 401 }])
  render(<Login onLogin={() => {}} />)
  await userEvent.type(screen.getByLabelText('Password'), 'x')
  await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
  expect(await screen.findByText('Wrong password, try again.')).toBeInTheDocument()
})
