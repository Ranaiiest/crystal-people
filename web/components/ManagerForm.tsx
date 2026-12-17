import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { currentMonth, dimensions, monthLabel } from '../lib/reviews'
import type { Coaching, Draft, Person, ProviderName, Providers, Review, Scores, Session } from '../lib/reviews'

export default function ManagerForm({ session }: { session: Session }) {
  const [team, setTeam] = useState<Person[]>([])
  const [employee, setEmployee] = useState('')
  const [month, setMonth] = useState(currentMonth)
  const [scores, setScores] = useState<Partial<Scores>>({})
  const [comment, setComment] = useState('')
  const [result, setResult] = useState<Coaching | null>(null)
  const [saved, setSaved] = useState('')
  const [issue, setIssue] = useState('')
  const [coachIssue, setCoachIssue] = useState('')
  const [busy, setBusy] = useState<'save' | 'coach' | null>(null)
  const [teamStatus, setTeamStatus] = useState('Loading the team…')
  const [attempt, retry] = useState(0)
  const [providers, setProviders] = useState<Providers | null>(null)
  const [provider, setProvider] = useState<ProviderName>('groq')
  const [model, setModel] = useState('')
  const draft = dimensions.every(({ key }) => Boolean(scores[key])) && comment.trim()
    ? { ...scores, comment: comment.trim() } as Draft : null

  useEffect(() => {
    const controller = new AbortController()
    api<Person[]>('/team', { token: session.token, signal: controller.signal }).then((list) => {
      if (controller.signal.aborted) return
      setTeam(list)
      setTeamStatus('')
    }).catch((error: Error) => {
      if (!controller.signal.aborted) setTeamStatus(error.message)
    })
    return () => controller.abort()
  }, [session.token, attempt])

  useEffect(() => {
    const controller = new AbortController()
    api<Providers>('/providers', { signal: controller.signal }).then((info) => {
      if (controller.signal.aborted) return
      setProviders(info)
      setProvider(info.default_provider)
      if (info.default_provider === 'ollama' && info.ollama_models.length) {
        setModel(info.ollama_models.includes(info.default_ollama_model) ? info.default_ollama_model : info.ollama_models[0])
      } else {
        setModel(info.cloud_models[0] ?? '')
      }
    }).catch(() => {
      if (!controller.signal.aborted) setProviders(null)
    })
    return () => controller.abort()
  }, [])

  function clearCoach() {
    setResult(null)
    setCoachIssue('')
  }

  function selectProvider(next: ProviderName) {
    if (next === 'ollama' && !providers?.ollama_online) return
    setProvider(next)
    if (providers) {
      if (next === 'ollama') {
        setModel(providers.ollama_models.includes(providers.default_ollama_model) ? providers.default_ollama_model : (providers.ollama_models[0] ?? ''))
      } else {
        setModel(providers.cloud_models[0] ?? '')
      }
    }
    clearCoach()
  }

  const availableModels = provider === 'ollama'
    ? (providers?.ollama_models ?? [])
    : (providers?.cloud_models ?? [])

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!draft || !employee || !month || busy) return
    setSaved('')
    setIssue('')
    setBusy('save')
    try {
      const review = await api<Review>('/reviews', {
        token: session.token,
        body: { ...draft, employee_id: employee, month: `${month}-01` },
      })
      setSaved(`Review saved for ${team.find((person) => person.id === review.employee_id)?.name} · ${monthLabel(review.month)}.`)
      setScores({})
      setComment('')
      clearCoach()
    } catch (error) {
      setIssue((error as Error).message)
    } finally {
      setBusy(null)
    }
  }

  async function coach() {
    if (!draft || busy) return
    clearCoach()
    setBusy('coach')
    try {
      setResult(await api<Coaching>('/coaching', {
        token: session.token,
        body: { ...draft, provider, ...(model ? { model } : {}) },
      }))
    } catch (error) {
      setCoachIssue((error as Error).message)
    } finally {
      setBusy(null)
    }
  }

  return (
    <form className="workspace-grid" onSubmit={save}>
      <section className="panel review-editor" aria-labelledby="review-heading">
        <p className="eyebrow">01 / REVIEW DETAILS</p>
        <h2 id="review-heading">Write a review</h2>
        <fieldset className="editor-fields" disabled={busy !== null}>
          <legend className="sr-only">Review details and ratings</legend>
          <div className="fields">
            <div>
              <label htmlFor="employee">Team member</label>
              <select id="employee" required value={employee} disabled={!team.length} onChange={(event) => { setEmployee(event.target.value); clearCoach() }}>
                <option value="">Select an employee</option>
                {team.map((person) => <option key={person.id} value={person.id}>{person.name}</option>)}
              </select>
            </div>
            <div><label htmlFor="month">Review month</label><input id="month" type="month" max={currentMonth()} value={month} required onChange={(event) => setMonth(event.target.value)} /></div>
          </div>
          {teamStatus && <p role="status">{teamStatus}</p>}
          {teamStatus && !teamStatus.startsWith('Loading') && <button className="button outline" type="button" onClick={() => { setTeamStatus('Loading the team…'); retry(attempt + 1) }}>Reload team</button>}
          <p className="scale">Rating scale: 1 = needs improvement, 5 = excellent.</p>
          {dimensions.map(({ key, label, detail }) => (
            <fieldset className="score-row" key={key}>
              <legend>{label}</legend>
              <div className="score-layout">
                <p>{detail}</p>
                <div className="score-options">
                  {[1, 2, 3, 4, 5].map((score) => <label className="score" key={score}>
                    <input className="sr-only" type="radio" name={key} value={score} checked={scores[key] === score} required onChange={() => { setScores({ ...scores, [key]: score }); clearCoach() }} />
                    <span>{score}</span>
                  </label>)}
                </div>
              </div>
            </fieldset>
          ))}
          <label htmlFor="comment">Manager feedback</label>
          <textarea id="comment" rows={5} maxLength={2000} required value={comment} onChange={(event) => { setComment(event.target.value); clearCoach() }} placeholder="Describe what you observed and agree on a next step." />
          <p className="counter">{comment.length} / 2,000 characters</p>
        </fieldset>
        <div className="form-end">
          <button className="button primary" disabled={busy !== null || !draft || !employee || !month}>{busy === 'save' ? 'Saving…' : 'Submit review'} <span aria-hidden="true">↗</span></button>
          {saved && <p className="success" role="status">{saved}</p>}
          {issue && <p className="error" role="alert">{issue}</p>}
        </div>
      </section>
      <aside className="panel coach" aria-labelledby="coach-heading">
        <p className="eyebrow">02 / OPTIONAL · {provider === 'ollama' ? 'LOCAL OLLAMA' : 'GROQ CLOUD'}</p>
        <h2 id="coach-heading">Feedback coach</h2>
        <p>Find what’s missing from your draft and turn it into a clear, actionable conversation.</p>
        <div className="provider-controls">
          <div className="provider-toggle" role="group" aria-label="AI provider">
            <button
              className={`button ${provider === 'ollama' ? 'primary' : 'outline'}`}
              type="button"
              disabled={busy !== null || !providers?.ollama_online}
              aria-pressed={provider === 'ollama'}
              onClick={() => selectProvider('ollama')}
            >
              Local
            </button>
            <button
              className={`button ${provider === 'groq' ? 'primary' : 'outline'}`}
              type="button"
              disabled={busy !== null}
              aria-pressed={provider === 'groq'}
              onClick={() => selectProvider('groq')}
            >
              Cloud
            </button>
          </div>
          <label htmlFor="coach-model">Model</label>
          <select
            id="coach-model"
            value={model}
            disabled={busy !== null || !availableModels.length || (provider === 'ollama' && !providers?.ollama_online)}
            onChange={(event) => { setModel(event.target.value); clearCoach() }}
          >
            {availableModels.length === 0 ? (
              <option value="">{provider === 'ollama' ? 'Ollama offline' : 'Default Groq model'}</option>
            ) : (
              availableModels.map((item) => <option key={item} value={item}>{item}</option>)
            )}
          </select>
          <p className="provider-status" role="status">
            {providers === null
              ? 'Checking local Ollama…'
              : providers.ollama_online
                ? `Local Ollama online (${providers.ollama_models.length} model${providers.ollama_models.length === 1 ? '' : 's'})`
                : 'Local Ollama offline — using Groq cloud'}
          </p>
        </div>
        <p className="demo-note">
          {provider === 'ollama'
            ? 'This sends your three scores and draft text to your local Ollama instance.'
            : 'This sends your three scores and draft text to Groq. Use fictional notes only; don’t include names or identifying details.'}
        </p>
        <button className="button outline" type="button" disabled={busy !== null || !draft} onClick={coach}>{busy === 'coach' ? 'Reviewing draft…' : 'Get coaching suggestions'}</button>
        {coachIssue && <p className="error" role="alert">{coachIssue}</p>}
        {result && (
          <div className="coach-result" aria-live="polite">
            <h3>Feedback gap</h3><p>{result.focus}</p>
            <h3>Question to consider</h3><p>{result.follow_up_question}</p>
            <h3>Suggested rewrite</h3><p className="multiline">{result.suggested_comment}</p>
            <button className="button outline" type="button" disabled={busy !== null} onClick={() => { setComment(result.suggested_comment); clearCoach(); document.getElementById('comment')?.focus() }}>Use rewrite as draft</button>
          </div>
        )}
      </aside>
    </form>
  )
}
