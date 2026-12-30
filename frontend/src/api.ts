export type Readiness = {
  status: 'ok' | 'unavailable'
  database: 'ok' | 'unavailable'
}

export async function fetchReadiness(signal: AbortSignal): Promise<Readiness> {
  const response = await fetch('/api/health/ready', { signal })
  // 503 is a real answer from the API: it is up, but its database is not
  if (!response.ok && response.status !== 503) {
    throw new Error(`API answered with ${response.status}`)
  }
  return response.json()
}
