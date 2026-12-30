import { useMutation, useQueryClient } from '@tanstack/react-query'
import { type SubmitEvent, useRef, useState } from 'react'
import { createJob, type JobDetails, type JobSection, type JobSummary } from './api.ts'
import { SavedList } from './SavedList.tsx'

const SECTION_LABELS: Record<JobSection['kind'], string> = {
  requirements: 'Requirements',
  responsibilities: 'Responsibilities',
  benefits: 'Benefits',
  company: 'Company',
  other: 'Other',
}

export function JobPanel() {
  const queryClient = useQueryClient()
  const form = useRef<HTMLFormElement>(null)
  const [savedId, setSavedId] = useState<string>()

  const save = useMutation({
    mutationFn: ({ text, title }: { text: string; title: string }) => createJob(text, title),
    onSuccess: (job) => {
      queryClient.setQueryData(['jobs', job.id], job)
      setSavedId(job.id)
      form.current?.reset()
      return queryClient.invalidateQueries({ queryKey: ['jobs'], exact: true })
    },
  })

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    save.mutate({ text: String(data.get('text')), title: String(data.get('title')) })
  }

  return (
    <section className="panel" aria-labelledby="job-title">
      <h2 id="job-title">Job description</h2>

      <form ref={form} onSubmit={handleSubmit}>
        <label>
          Job title (optional)
          <input type="text" name="title" maxLength={200} autoComplete="off" />
          <small>If empty, the first line of the text is used</small>
        </label>
        <label>
          Full text of the job post
          <textarea name="text" rows={12} required />
        </label>
        {save.isError && <p role="alert">{save.error.message}</p>}
        <button type="submit" className="primary" disabled={save.isPending}>
          {save.isPending ? 'Saving…' : 'Save job'}
        </button>
      </form>

      <SavedList<JobSummary, JobDetails>
        collection="jobs"
        title="Saved jobs"
        openId={savedId}
        label={(job) => job.title}
        renderDetails={(job) =>
          job.sections.map((section, index) => (
            <div key={index} className="job-section">
              <h4>
                {SECTION_LABELS[section.kind]}{' '}
                {section.heading && <small>{section.heading}</small>}
              </h4>
              <p className="document-text">{section.text}</p>
            </div>
          ))
        }
      />
    </section>
  )
}
