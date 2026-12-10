import { render, screen } from '@testing-library/react'
import { expect, it } from 'vitest'
import App from './App'
import { mockFetch } from './test-utils'

it('shows login when not logged in', async () => {
  mockFetch([{ path: '/api/me', body: {}, status: 401 }])
  render(<App />)
  expect(await screen.findByRole('button', { name: 'Log in' })).toBeInTheDocument()
})
