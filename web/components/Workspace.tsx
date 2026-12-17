'use client'

import { useEffect, useRef, useState } from 'react'
import { api } from '../lib/api'
import type { Person, Session } from '../lib/reviews'
import ManagerForm from './ManagerForm'
import Timeline from './Timeline'

export default function Workspace() {
  const [session, setSession] = useState<Session | null>(null)
  const [people, setPeople] = useState<Person[] | null>(null)
  const [selected, setSelected] = useState('')
  const [attempt, retry] = useState(0)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const main = useRef<HTMLElement>(null)
  const moved = useRef(false)

  useEffect(() => {
    const controller = new AbortController()
    api<Person[]>('/demo/users', { signal: controller.signal }).then((list) => {
      if (!controller.signal.aborted) setPeople(list)
    }).catch((err: Error) => {
      if (!controller.signal.aborted) setError(err.message)
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false)
    })
    return () => controller.abort()
  }, [attempt])

  useEffect(() => {
    if (moved.current) main.current?.focus()
  }, [session])

  async function signIn(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const next = await api<Session>('/demo/login', { body: { user_id: selected } })
      moved.current = true
      setSession(next)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <header className="topbar">
        <div className="frame topbar-inner">
          <div className="wordmark"><span className="mark" aria-hidden="true"><svg viewBox="0 0 24 24" width="24" height="24" fill="none"><path d="M12 2 21 7v10l-9 5-9-5V7L12 2Zm0 0v20M3 7l9 5 9-5M3 17l9-5 9 5" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round"/></svg></span> Crystal<span>People</span></div>
          {session ? <button className="button outline" onClick={() => { setSession(null); setError('') }}>Switch identity</button> : <span className="badge">DEMO WORKSPACE</span>}
        </div>
      </header>
      <main className={`frame content ${session ? '' : 'welcome'}`} ref={main} tabIndex={-1}>
        {session ? (
          <>
            <p className="eyebrow">{session.user.role === 'manager' ? 'MANAGER WORKSPACE' : 'EMPLOYEE WORKSPACE'}</p>
            <h1>{session.user.role === 'manager' ? 'Monthly check-in' : 'Your review timeline'}</h1>
            <p className="intro">Signed in as <strong>{session.user.name}</strong>. {session.user.role === 'manager' ? 'Record scores and feedback for a team member.' : 'See your monthly scores and manager feedback, newest first.'}</p>
            {session.user.role === 'manager' ? <ManagerForm session={session} /> : <Timeline session={session} />}
          </>
        ) : (
          <>
            <section className="welcome-copy">
              <p className="eyebrow"><span className="rule" /> CRYSTAL GROUP · PEOPLE OPERATIONS</p>
              <h1>Make every<br className="desktop" /> check-in count<span>.</span></h1>
              <p className="intro">One place for monthly scores, thoughtful feedback, and a clear record of progress.</p>
              <div className="facts"><span><strong>20</strong> demo employees</span><span><strong>03</strong> score dimensions</span></div>
            </section>
            <section className="panel sign-in" aria-labelledby="sign-in-heading">
              <p className="eyebrow">01 / ACCESS</p>
              <h2 id="sign-in-heading">Sign in to the demo</h2>
              <p>Choose a fictional profile to explore either role. No password is required.</p>
              <form onSubmit={signIn}>
                <label htmlFor="identity">Demo identity</label>
                <select id="identity" value={selected} onChange={(event) => setSelected(event.target.value)} disabled={!people || busy} required>
                  <option value="">{loading ? 'Loading identities…' : 'Choose an identity'}</option>
                  {(['manager', 'employee'] as const).map((role) => <optgroup key={role} label={role === 'manager' ? 'Manager' : 'Employees'}>
                    {people?.filter((person) => person.role === role).map((person) => <option key={person.id} value={person.id}>{person.name}</option>)}
                  </optgroup>)}
                </select>
                <button className="button primary" disabled={!selected || busy}>{busy ? 'Signing in…' : 'Open workspace'} <span aria-hidden="true">↗</span></button>
                {error && <p className="error" role="alert">{error}</p>}
                {!loading && !people && <button className="button outline" type="button" onClick={() => { setLoading(true); setError(''); retry(attempt + 1) }}>Reload identities</button>}
              </form>
              <p className="demo-note">Fictional data only. Anyone can switch demo identities.</p>
            </section>
          </>
        )}
      </main>
      <footer className="frame footer"><span>Crystal Group / People Operations</span><span>Crystal People Lite</span></footer>
    </>
  )
}
