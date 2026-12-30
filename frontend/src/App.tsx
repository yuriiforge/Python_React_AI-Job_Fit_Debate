import { ApiStatus } from './ApiStatus.tsx'

export function App() {
  return (
    <>
      <header>
        <h1>Job Fit Debate</h1>
      </header>
      <main>
        <p className="lead">Should you apply for this job? Two AI agents argue, a judge decides.</p>
        <ApiStatus />
      </main>
    </>
  )
}
