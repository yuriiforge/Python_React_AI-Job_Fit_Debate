export type Readiness = {
  status: 'ok' | 'unavailable'
  database: 'ok' | 'unavailable'
}

export type ContactKind = 'name' | 'email' | 'phone' | 'address' | 'link' | 'birth_date'

export type CvPreview = {
  text: string
  // Only the kinds that were found
  removed: Partial<Record<ContactKind, number>>
}

export type CvSummary = { id: string; created_at: string }
export type CvDetails = CvSummary & { redacted_text: string }

export type JobSection = {
  kind: 'requirements' | 'responsibilities' | 'benefits' | 'company' | 'other'
  heading: string | null
  text: string
}

export type JobSummary = { id: string; title: string; created_at: string }
export type JobDetails = JobSummary & { text: string; sections: JobSection[] }

export async function fetchReadiness(signal: AbortSignal): Promise<Readiness> {
  const response = await fetch('/api/health/ready', { signal })
  // 503 is a real answer from the API: it is up, but its database is not
  if (!response.ok && response.status !== 503) {
    throw new Error(`API answered with ${response.status}`)
  }
  return response.json()
}

export function previewCv(file: File, names: string[]): Promise<CvPreview> {
  const body = new FormData()
  body.append('file', file)
  for (const name of names) body.append('names', name)
  return request('/api/cvs/preview', { method: 'POST', body })
}

export function createCv(text: string, names: string[]): Promise<CvDetails> {
  return request('/api/cvs', jsonBody({ text, names }))
}

export function createJob(text: string, title: string): Promise<JobDetails> {
  return request('/api/jobs', jsonBody({ text, title }))
}

export type Collection = 'cvs' | 'jobs'

export function fetchList<Item>(collection: Collection, signal: AbortSignal): Promise<Item[]> {
  return request(`/api/${collection}`, { signal })
}

export function fetchOne<Item>(
  collection: Collection,
  id: string,
  signal: AbortSignal,
): Promise<Item> {
  return request(`/api/${collection}/${id}`, { signal })
}

export function deleteOne(collection: Collection, id: string): Promise<void> {
  return request(`/api/${collection}/${id}`, { method: 'DELETE' })
}

function jsonBody(data: unknown): RequestInit {
  return {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }
}

async function request<Result>(url: string, init: RequestInit): Promise<Result> {
  let response: Response
  try {
    response = await fetch(url, init)
  } catch (error) {
    if (init.signal?.aborted) throw error
    throw new Error('Could not reach the server. Check your connection and try again.', {
      cause: error,
    })
  }
  if (!response.ok) throw new Error(await errorMessage(response))
  return response.status === 204 ? (undefined as Result) : response.json()
}

async function errorMessage(response: Response): Promise<string> {
  const body: unknown = await response.json().catch(() => null)
  if (body && typeof body === 'object' && 'detail' in body) {
    const { detail } = body
    if (typeof detail === 'string') return detail
    // FastAPI reports invalid fields as a list
    if (Array.isArray(detail) && typeof detail[0]?.msg === 'string') return detail[0].msg
  }
  return `Something went wrong on the server (error ${response.status}). Try again.`
}
