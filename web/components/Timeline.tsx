import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { dateLabel, dimensions, monthLabel } from '../lib/reviews'
import type { Review, Session } from '../lib/reviews'

export default function Timeline({ session }: { session: Session }) {
  const [history, setHistory] = useState<Review[] | null>(null)
  const [error, setError] = useState('')
  const [attempt, retry] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    api<Review[]>('/reviews/me', { token: session.token, signal: controller.signal }).then((reviews) => {
      if (!controller.signal.aborted) setHistory(reviews)
    }).catch((err: Error) => {
      if (!controller.signal.aborted) setError(err.message)
    })
    return () => controller.abort()
  }, [session.token, attempt])

  return (
    <section className="history" aria-labelledby="history-heading">
      <h2 id="history-heading">Monthly history {history && <span className="badge">{history.length} {history.length === 1 ? 'review' : 'reviews'}</span>}</h2>
      {error ? <div className="panel"><p className="error" role="alert">{error}</p><button className="button outline" onClick={() => { setError(''); retry(attempt + 1) }}>Try again</button></div>
        : !history ? <p role="status">Loading your reviews…</p>
          : history.length === 0 ? <div className="panel"><h3>No reviews yet</h3><p>When a manager submits your first review, it’ll appear here.</p></div>
            : (
              <ol className="timeline">
                {history.map((review) => (
                  <li className="panel" key={review.id}>
                    <p className="eyebrow">MONTHLY CHECK-IN</p>
                    <h3><time dateTime={review.month.slice(0, 7)}>{monthLabel(review.month)}</time></h3>
                    <p>Submitted <time dateTime={review.created_at}>{dateLabel(review.created_at)}</time></p>
                    <dl className="metrics">{dimensions.map(({ key, label }) => <div key={key}><dt>{label}</dt><dd>{review[key]}<span> / 5</span></dd></div>)}</dl>
                    <h4>Manager feedback</h4>
                    <p className="multiline">{review.comment}</p>
                  </li>
                ))}
              </ol>
            )}
    </section>
  )
}
