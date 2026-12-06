import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import './App.css'

type CheckResponse = {
  authenticated: boolean
  csrf_token: string
  google_sso_enabled: boolean
}

type UserInfo = {
  user_id: string
  auth_provider: string
}

type ApiError = {
  detail?: string
}

const API = '/api/auth'

async function getError(response: Response) {
  const body = (await response.json()) as ApiError
  return body.detail ?? 'The request could not be completed.'
}

function App() {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [userId, setUserId] = useState('')
  const [password, setPassword] = useState('')
  const [csrfToken, setCsrfToken] = useState('')
  const [user, setUser] = useState<UserInfo | null>(null)
  const [googleEnabled, setGoogleEnabled] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(true)

  useEffect(() => {
    let active = true

    async function loadSession() {
      try {
        const checkResponse = await fetch(`${API}/check`, {
          credentials: 'include',
        })
        if (!checkResponse.ok) throw new Error(await getError(checkResponse))
        const check = (await checkResponse.json()) as CheckResponse
        if (!active) return

        setCsrfToken(check.csrf_token)
        setGoogleEnabled(check.google_sso_enabled)
        if (check.authenticated) {
          const userResponse = await fetch(`${API}/userinfo`, {
            credentials: 'include',
          })
          if (!userResponse.ok) throw new Error(await getError(userResponse))
          const userInfo = (await userResponse.json()) as UserInfo
          if (active) setUser(userInfo)
        }
      } catch (error) {
        if (active) {
          setMessage(
            error instanceof Error ? error.message : 'Unable to connect to the API.',
          )
        }
      } finally {
        if (active) setBusy(false)
      }
    }

    void loadSession()
    return () => {
      active = false
    }
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setMessage('')
    setBusy(true)

    try {
      const response = await fetch(
        `${API}/${mode === 'register' ? 'register' : 'login'}`,
        {
          method: 'POST',
          credentials: 'include',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRF-Token': csrfToken,
          },
          body: JSON.stringify({ user_id: userId, password }),
        },
      )
      if (!response.ok) throw new Error(await getError(response))

      const checkResponse = await fetch(`${API}/check`, {
        credentials: 'include',
      })
      if (!checkResponse.ok) throw new Error(await getError(checkResponse))
      const check = (await checkResponse.json()) as CheckResponse
      setCsrfToken(check.csrf_token)
      setUser({ user_id: userId.trim().toLowerCase(), auth_provider: 'local' })
      setPassword('')
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Unable to sign in. Try again.',
      )
    } finally {
      setBusy(false)
    }
  }

  async function signOut() {
    setMessage('')
    setBusy(true)
    try {
      const response = await fetch(`${API}/logout`, {
        method: 'POST',
        credentials: 'include',
        headers: { 'X-CSRF-Token': csrfToken },
      })
      if (!response.ok) throw new Error(await getError(response))
      const checkResponse = await fetch(`${API}/check`, {
        credentials: 'include',
      })
      if (!checkResponse.ok) throw new Error(await getError(checkResponse))
      const check = (await checkResponse.json()) as CheckResponse
      setCsrfToken(check.csrf_token)
      setUser(null)
      setMode('login')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Unable to sign out.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="page">
      <section className="card" aria-live="polite">
        <div className="brand-mark" aria-hidden="true">A</div>
        {busy && !user ? (
          <p className="intro">Checking your session…</p>
        ) : user ? (
          <>
            <h1>Welcome</h1>
            <p className="intro">
              Signed in as <strong>{user.user_id}</strong>
            </p>
            <p className="provider">
              Sign-in method: {user.auth_provider === 'google' ? 'Google' : 'User ID'}
            </p>
            <button className="primary-button" disabled={busy} onClick={signOut}>
              Sign out
            </button>
          </>
        ) : (
          <>
            <h1>{mode === 'login' ? 'Welcome back' : 'Create your account'}</h1>
            <p className="intro">
              {mode === 'login'
                ? 'Sign in with your User ID and password to continue.'
                : 'Choose a User ID and password to get started.'}
            </p>

            <form onSubmit={submit}>
              <div className="field">
                <label htmlFor="user-id">User ID</label>
                <input
                  id="user-id"
                  autoComplete="username"
                  maxLength={64}
                  minLength={mode === 'register' ? 3 : undefined}
                  placeholder="Enter your User ID"
                  required
                  value={userId}
                  onChange={(event) => setUserId(event.target.value)}
                />
              </div>

              <div className="field">
                <label htmlFor="password">Password</label>
                <div className="password-wrap">
                  <input
                    id="password"
                    autoComplete={
                      mode === 'register' ? 'new-password' : 'current-password'
                    }
                    maxLength={128}
                    minLength={mode === 'register' ? 8 : undefined}
                    placeholder="Enter your password"
                    required
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                  />
                  <button
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    aria-pressed={showPassword}
                    className="password-toggle"
                    onClick={() => setShowPassword(!showPassword)}
                    type="button"
                  >
                    {showPassword ? 'Hide' : 'Show'}
                  </button>
                </div>
              </div>

              <button className="primary-button" disabled={busy} type="submit">
                {busy
                  ? 'Please wait…'
                  : mode === 'login'
                    ? 'Sign in'
                    : 'Create account'}
              </button>
            </form>

            <p className="switch-mode">
              {mode === 'login' ? 'New here?' : 'Already registered?'}{' '}
              <button
                onClick={() => {
                  setMode(mode === 'login' ? 'register' : 'login')
                  setMessage('')
                }}
                type="button"
              >
                {mode === 'login' ? 'Create an account' : 'Sign in'}
              </button>
            </p>

            {googleEnabled ? (
              <a className="google-button" href={`${API}/sso/google/login`}>
                Continue with Google
              </a>
            ) : (
              <div className="google-login">
                <button className="google-button" disabled type="button">
                  Google sign-in not configured
                </button>
                <p className="google-help">
                  Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET on the API
                  server to enable Google sign-in.
                </p>
              </div>
            )}
          </>
        )}

        {message && (
          <p className="notice" role="alert">
            {message}
          </p>
        )}

        <p className="footer">Secure account access</p>
      </section>
    </main>
  )
}

export default App
