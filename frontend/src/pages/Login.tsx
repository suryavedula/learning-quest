import { useState } from 'react'
import { api } from '../api'

export default function Login({ onLogin }: { onLogin: () => void }) {
  const [pw, setPw] = useState('')
  const [err, setErr] = useState<string | null>(null)
  return (
    <main className="login">
      <h1>Learning Quest</h1>
      <form
        className="card"
        onSubmit={async (e) => {
          e.preventDefault()
          try {
            await api.login(pw)
            onLogin()
          } catch (x) {
            setErr(String(x).includes('429') ? 'Too many tries. Wait 15 minutes.' : 'Wrong password, try again.')
          }
        }}
      >
        <label>Password<input type="password" value={pw} onChange={(e) => setPw(e.target.value)} autoFocus /></label>
        <button className="primary" type="submit">Log in</button>
        {err && <p className="error">{err}</p>}
      </form>
    </main>
  )
}
