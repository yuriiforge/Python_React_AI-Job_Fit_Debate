import { useMutation, useQueryClient } from '@tanstack/react-query'
import { type SubmitEvent, useRef, useState } from 'react'
import { type ContactKind, createCv, type CvDetails, type CvSummary, previewCv } from './api.ts'
import { formatDate } from './format.ts'
import { SavedList } from './SavedList.tsx'

const KIND_LABELS: Record<ContactKind, string> = {
  name: 'name',
  email: 'email',
  phone: 'phone',
  address: 'address',
  link: 'profile link',
  birth_date: 'birth date',
}

const MAX_NAMES = 5

export function CvPanel() {
  const queryClient = useQueryClient()
  const inputForm = useRef<HTMLFormElement>(null)
  const [namesError, setNamesError] = useState('')
  const [text, setText] = useState('')
  const [savedId, setSavedId] = useState<string>()

  const preview = useMutation({
    mutationFn: ({ file, names }: { file: File; names: string[] }) => previewCv(file, names),
    onSuccess: (result) => setText(result.text),
  })
  const save = useMutation({
    mutationFn: ({ names }: { names: string[] }) => createCv(text, names),
    onSuccess: (cv) => {
      queryClient.setQueryData(['cvs', cv.id], cv)
      setSavedId(cv.id)
      backToInput()
      inputForm.current?.reset()
      return queryClient.invalidateQueries({ queryKey: ['cvs'], exact: true })
    },
  })

  function backToInput() {
    preview.reset()
    save.reset()
    setText('')
  }

  function handlePreview(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const names = String(data.get('names'))
      .split(',')
      .map((name) => name.trim())
      .filter(Boolean)
    if (names.length === 0 || names.length > MAX_NAMES) {
      setNamesError(names.length ? `Enter up to ${MAX_NAMES} spellings.` : 'Enter your name.')
      return
    }
    setNamesError('')
    preview.mutate({ file: data.get('file') as File, names })
  }

  function handleSave(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (preview.variables) save.mutate({ names: preview.variables.names })
  }

  const inputError = namesError || preview.error?.message

  return (
    <section className="panel" aria-labelledby="cv-title">
      <h2 id="cv-title">Your CV</h2>

      {/* Hidden, not removed, so the chosen file is still there when the user goes back */}
      <form ref={inputForm} onSubmit={handlePreview} hidden={preview.isSuccess}>
        <label>
          CV file
          <input type="file" name="file" accept=".pdf,.docx,.txt,.md" required />
          <small>PDF, DOCX or plain text, up to 5 MB</small>
        </label>
        <label>
          Your name, as written in the CV
          <input type="text" name="names" maxLength={300} autoComplete="off" required />
          <small>
            Used only to remove it from the text. Separate different spellings with commas: Олена
            Коваленко, Olena Kovalenko
          </small>
        </label>
        <div className="notice">
          <strong>Where your data goes</strong>
          <p>
            Your contact details are removed first, and you check the result before anything is
            saved. The original file and your name are not stored.
          </p>
          <p>
            When you run a debate with real models, the cleaned text is sent to OpenAI, DeepSeek and
            Anthropic. DeepSeek stores data in China. Anthropic keeps requests for 30 days.
          </p>
        </div>
        {inputError && <p role="alert">{inputError}</p>}
        <button type="submit" className="primary" disabled={preview.isPending}>
          {preview.isPending ? 'Reading the file…' : 'Read CV'}
        </button>
      </form>

      {preview.isSuccess && (
        <form onSubmit={handleSave}>
          <h3 tabIndex={-1} ref={focusOnMount}>
            Check the text before saving
          </h3>
          <p>{describeRemoved(preview.data.removed)}</p>
          {!preview.data.removed.name && (
            <p className="warning">
              <strong>Your name was not found in this CV.</strong> It may still be in the text. Go
              back and enter it exactly as written, or delete it below.
            </p>
          )}
          <label>
            CV text
            <textarea
              rows={16}
              value={text}
              onChange={(event) => setText(event.target.value)}
              disabled={save.isPending}
              required
            />
            <small>
              Automatic removal can miss something. Delete anything you don't want to share.
            </small>
          </label>
          {save.isError && <p role="alert">{save.error.message}</p>}
          <div className="actions">
            <button type="submit" className="primary" disabled={save.isPending}>
              {save.isPending ? 'Saving…' : 'Save CV'}
            </button>
            <button type="button" onClick={backToInput} disabled={save.isPending}>
              Change file or name
            </button>
          </div>
        </form>
      )}

      <SavedList<CvSummary, CvDetails>
        collection="cvs"
        title="Saved CVs"
        openId={savedId}
        label={(cv) => `CV from ${formatDate(cv.created_at)}`}
        renderDetails={(cv) => <p className="document-text">{cv.redacted_text}</p>}
      />
    </section>
  )
}

function focusOnMount(element: HTMLElement | null) {
  element?.focus()
}

function describeRemoved(removed: Partial<Record<ContactKind, number>>): string {
  const parts = Object.entries(removed).map(
    ([kind, count]) => `${KIND_LABELS[kind as ContactKind]} (${count})`,
  )
  return parts.length ? `Removed: ${parts.join(', ')}.` : 'No contact details were found.'
}
