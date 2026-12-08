"use client"

import * as React from "react"

import { api, type Paginated } from "@/lib/api"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Field, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"

export type PickerUser = {
  id: number
  email: string
  display_name: string
  role: string
  is_active: boolean
}

export type PickerVenue = {
  id: number
  name: string
  address: string
  city: { id: number; name: string }
  is_active: boolean
}

const ROLE_LABELS: Record<string, string> = {
  user: "użytkownik",
  owner: "właściciel",
  admin: "administrator",
}

type Props<T extends { id: number }> = {
  id: string
  label: string
  placeholder: string
  path: string
  value: T | null
  onChange: (item: T | null) => void
  render: (item: T) => React.ReactNode
}

function SearchPicker<T extends { id: number }>({
  id,
  label,
  placeholder,
  path,
  value,
  onChange,
  render,
}: Props<T>) {
  const [q, setQ] = React.useState("")
  const [items, setItems] = React.useState<T[]>([])
  const [error, setError] = React.useState<string | null>(null)

  React.useEffect(() => {
    if (value) return
    const timer = setTimeout(() => {
      const query = q.trim() ? `&q=${encodeURIComponent(q.trim())}` : ""
      api<Paginated<T>>(`${path}${query}`)
        .then((d) => {
          setItems(d.items)
          setError(null)
        })
        .catch((e) => {
          setItems([])
          setError((e as Error).message)
        })
    }, 250)
    return () => clearTimeout(timer)
  }, [q, path, value])

  return (
    <Field>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      {value ? (
        <div className="flex items-center justify-between gap-2 rounded-md border bg-muted/40 p-3">
          <div className="min-w-0">{render(value)}</div>
          <Button
            type="button"
            size="sm"
            variant="ghost"
            onClick={() => onChange(null)}
          >
            Zmień
          </Button>
        </div>
      ) : (
        <>
          <Input
            id={id}
            type="search"
            placeholder={placeholder}
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <div className="max-h-60 overflow-y-auto rounded-md border">
            {error ? (
              <p className="p-3 text-sm text-destructive">{error}</p>
            ) : items.length === 0 ? (
              <p className="p-3 text-sm text-muted-foreground">Brak wyników.</p>
            ) : (
              items.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="block w-full border-b p-3 text-left last:border-0 hover:bg-muted"
                  onClick={() => onChange(item)}
                >
                  {render(item)}
                </button>
              ))
            )}
          </div>
        </>
      )}
    </Field>
  )
}

function UserPreview({ user }: { user: PickerUser }) {
  return (
    <div className="min-w-0">
      <div className="font-medium">{user.display_name}</div>
      <div className="truncate text-sm text-muted-foreground">
        {user.email} · {ROLE_LABELS[user.role] ?? user.role}
      </div>
    </div>
  )
}

export function VenuePreview({ venue }: { venue: PickerVenue }) {
  return (
    <div className="min-w-0">
      <div className="flex items-center gap-2 font-medium">
        {venue.name}
        {!venue.is_active && <Badge variant="destructive">Nieaktywny</Badge>}
      </div>
      <div className="truncate text-sm text-muted-foreground">
        {venue.address}, {venue.city.name}
      </div>
    </div>
  )
}

export function UserPicker(
  props: Pick<Props<PickerUser>, "id" | "value" | "onChange">
) {
  return (
    <SearchPicker
      {...props}
      label="Użytkownik"
      placeholder="Szukaj po nazwie lub e-mailu"
      path="/admin/users?is_active=true&page_size=5"
      render={(u) => <UserPreview user={u} />}
    />
  )
}

export function VenuePicker({
  onlyActive = false,
  ...props
}: Pick<Props<PickerVenue>, "id" | "value" | "onChange"> & {
  onlyActive?: boolean
}) {
  return (
    <SearchPicker
      {...props}
      label="Lokal"
      placeholder="Szukaj po nazwie lub adresie"
      path={`/admin/venues?page_size=5${onlyActive ? "&is_active=true" : ""}`}
      render={(v) => <VenuePreview venue={v} />}
    />
  )
}
