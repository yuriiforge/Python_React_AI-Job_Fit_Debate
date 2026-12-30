import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type ReactNode, useState } from 'react'
import { type Collection, deleteOne, fetchList, fetchOne } from './api.ts'

type Props<Summary, Details> = {
  collection: Collection
  title: string
  // The item that was just saved: shown open
  openId: string | undefined
  label: (item: Summary) => string
  renderDetails: (item: Details) => ReactNode
}

export function SavedList<Summary extends { id: string }, Details>({
  collection,
  title,
  openId,
  label,
  renderDetails,
}: Props<Summary, Details>) {
  const list = useQuery({
    queryKey: [collection],
    queryFn: ({ signal }) => fetchList<Summary>(collection, signal),
    retry: 1,
  })

  return (
    <div className="saved">
      <h3>{title}</h3>
      {list.isPending && <p className="muted">Loading…</p>}
      {list.isError && <p role="alert">{list.error.message}</p>}
      {list.data?.length === 0 && <p className="muted">Nothing saved yet.</p>}
      {list.data && list.data.length > 0 && (
        <ul>
          {list.data.map((item) => (
            <SavedItem<Details>
              key={item.id}
              collection={collection}
              id={item.id}
              label={label(item)}
              startOpen={item.id === openId}
              renderDetails={renderDetails}
            />
          ))}
        </ul>
      )}
    </div>
  )
}

type ItemProps<Details> = {
  collection: Collection
  id: string
  label: string
  startOpen: boolean
  renderDetails: (item: Details) => ReactNode
}

function SavedItem<Details>({
  collection,
  id,
  label,
  startOpen,
  renderDetails,
}: ItemProps<Details>) {
  const queryClient = useQueryClient()
  const [isOpen, setIsOpen] = useState(startOpen)

  const details = useQuery({
    queryKey: [collection, id],
    queryFn: ({ signal }) => fetchOne<Details>(collection, id, signal),
    enabled: isOpen,
    retry: 1,
    staleTime: Infinity, // saved items never change
  })
  const remove = useMutation({
    mutationFn: () => deleteOne(collection, id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: [collection], exact: true })
      queryClient.removeQueries({ queryKey: [collection, id] })
    },
  })

  function handleDelete() {
    if (window.confirm(`Delete "${label}"? This can't be undone.`)) remove.mutate()
  }

  return (
    <li>
      <details open={isOpen} onToggle={(event) => setIsOpen(event.currentTarget.open)}>
        <summary>{label}</summary>
        {details.isLoading && <p className="muted">Loading…</p>}
        {details.isError && <p role="alert">{details.error.message}</p>}
        {details.data && renderDetails(details.data)}
      </details>
      <button
        type="button"
        onClick={handleDelete}
        disabled={remove.isPending}
        aria-label={`Delete ${label}`}
      >
        Delete
      </button>
      {remove.isError && <p role="alert">{remove.error.message}</p>}
    </li>
  )
}
