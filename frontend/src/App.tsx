import { ApiStatus } from './ApiStatus.tsx'
import { CvPanel } from './CvPanel.tsx'
import { JobPanel } from './JobPanel.tsx'

export function App() {
  return (
    <>
      <header>
        <h1>Job Fit Debate</h1>
      </header>
      <main>
        <p className="lead">Should you apply for this job? Two AI agents argue, a judge decides.</p>
        <ApiStatus />
        <div className="panels">
          <CvPanel />
          <JobPanel />
        </div>
      </main>
    </>
  )
}
