import { useQuery } from '@tanstack/react-query'
import { fetchReadiness } from './api.ts'

export function ApiStatus() {
  const { data, isError, isFetching, refetch } = useQuery({
    queryKey: ['readiness'],
    queryFn: ({ signal }) => fetchReadiness(signal),
    retry: 1,
  })

  let state = 'checking'
  let label = 'Checking the API…'
  if (isError) {
    state = 'down'
    label = 'API is not reachable'
  } else if (data?.database === 'ok') {
    state = 'ok'
    label = 'API and database are running'
  } else if (data) {
    state = 'down'
    label = 'API is running, but its database is not'
  }

  return (
    <div className="status">
      <span className="status-dot" data-state={state} aria-hidden="true" />
      <span role="status">{label}</span>
      <button type="button" onClick={() => refetch()} disabled={isFetching}>
        Check again
      </button>
    </div>
  )
}
