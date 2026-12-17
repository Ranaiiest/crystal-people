const base = (process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000').replace(/\/+$/, '')

type Options = { token?: string; body?: object; signal?: AbortSignal }

export async function api<T>(path: string, { token, body, signal }: Options = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${base}/v1${path}`, {
      method: body ? 'POST' : 'GET',
      headers: {
        ...(body ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
      cache: 'no-store',
      signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(40_000)]) : AbortSignal.timeout(40_000),
    })
  } catch {
    throw new Error('Could not reach the API. Check the connection and try again.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = data?.detail
    throw new Error(typeof detail === 'string' ? detail : detail?.[0]?.msg || 'The request could not be completed.')
  }
  if (data === null) throw new Error('The API returned an unexpected response.')
  return data as T
}
