"use client"

import * as React from "react"
import Link from "next/link"
import { useParams } from "next/navigation"

import { api, DAY_NAMES, type Venue } from "@/lib/api"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Checkbox } from "@/components/ui/checkbox"
import { Field, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"

type Message = { ok: boolean; text: string } | null

function Feedback({ message }: { message: Message }) {
  if (!message) return null
  return (
    <Alert variant={message.ok ? "default" : "destructive"}>
      <AlertDescription>{message.text}</AlertDescription>
    </Alert>
  )
}

// Monday first, as people expect; values are backend day_of_week (0 = Sunday).
const WEEK = [1, 2, 3, 4, 5, 6, 0]

type DayRow = { open: boolean; open_time: string; close_time: string }

function HoursCard({ venue }: { venue: Venue }) {
  const [days, setDays] = React.useState<Record<number, DayRow>>(() =>
    Object.fromEntries(
      WEEK.map((d) => {
        const h = venue.opening_hours.find((o) => o.day_of_week === d)
        return [
          d,
          h
            ? { open: true, open_time: h.open_time, close_time: h.close_time }
            : { open: false, open_time: "11:00", close_time: "23:00" },
        ]
      })
    )
  )
  const [message, setMessage] = React.useState<Message>(null)

  const update = (d: number, patch: Partial<DayRow>) =>
    setDays((prev) => ({ ...prev, [d]: { ...prev[d], ...patch } }))

  async function save() {
    try {
      await api(`/venues/${venue.id}/opening-hours`, {
        method: "PUT",
        body: JSON.stringify({
          days: WEEK.filter((d) => days[d].open).map((d) => ({
            day_of_week: d,
            open_time: days[d].open_time,
            close_time: days[d].close_time,
          })),
        }),
      })
      setMessage({ ok: true, text: "Zapisano godziny otwarcia." })
    } catch (err) {
      setMessage({ ok: false, text: (err as Error).message })
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Godziny otwarcia</CardTitle>
        <CardDescription>
          Godzina zamknięcia wcześniejsza niż otwarcia oznacza zamknięcie po
          północy (np. 11:00–04:00).
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {WEEK.map((d) => (
          <div key={d} className="flex flex-wrap items-center gap-3">
            <Field orientation="horizontal" className="w-36">
              <Checkbox
                id={`open-${d}`}
                aria-label={`${DAY_NAMES[d]} – otwarte`}
                checked={days[d].open}
                onCheckedChange={(checked) => update(d, { open: checked })}
              />
              <FieldLabel htmlFor={`open-${d}`} className="font-normal">
                {DAY_NAMES[d]}
              </FieldLabel>
            </Field>
            {days[d].open ? (
              <>
                <Input
                  type="time"
                  aria-label={`${DAY_NAMES[d]} – otwarcie`}
                  className="w-28"
                  value={days[d].open_time}
                  onChange={(e) => update(d, { open_time: e.target.value })}
                />
                <span>–</span>
                <Input
                  type="time"
                  aria-label={`${DAY_NAMES[d]} – zamknięcie`}
                  className="w-28"
                  value={days[d].close_time}
                  onChange={(e) => update(d, { close_time: e.target.value })}
                />
              </>
            ) : (
              <span className="text-sm text-muted-foreground">Zamknięte</span>
            )}
          </div>
        ))}
        <Feedback message={message} />
      </CardContent>
      <CardFooter>
        <Button onClick={save}>Zapisz godziny</Button>
      </CardFooter>
    </Card>
  )
}

type MenuItem = { id: number; name: string; price: string }

function MenuRow({
  venueId,
  item,
  onChanged,
  onError,
}: {
  venueId: number
  item: MenuItem
  onChanged: () => void
  onError: (text: string) => void
}) {
  const [name, setName] = React.useState(item.name)
  const [price, setPrice] = React.useState(item.price)
  const dirty = name !== item.name || price !== item.price

  async function save() {
    try {
      await api(`/venues/${venueId}/menu-items/${item.id}`, {
        method: "PATCH",
        body: JSON.stringify({ name, price }),
      })
      onChanged()
    } catch (err) {
      onError((err as Error).message)
    }
  }

  async function remove() {
    if (!confirm(`Usunąć „${item.name}” z menu?`)) return
    try {
      await api(`/venues/${venueId}/menu-items/${item.id}`, {
        method: "DELETE",
      })
      onChanged()
    } catch (err) {
      onError((err as Error).message)
    }
  }

  return (
    <div className="flex items-center gap-2">
      <Input
        aria-label="Nazwa"
        value={name}
        onChange={(e) => setName(e.target.value)}
      />
      <Input
        aria-label="Cena (zł)"
        type="number"
        step="0.01"
        min="0.01"
        className="w-28"
        value={price}
        onChange={(e) => setPrice(e.target.value)}
      />
      {/* Each item saves on its own; the button only wakes up after a change. */}
      <Button
        size="sm"
        variant={dirty ? "default" : "ghost"}
        disabled={!dirty}
        onClick={save}
        className="w-20"
      >
        {dirty ? "Zapisz" : "Zapisano"}
      </Button>
      <Button size="sm" variant="destructive" onClick={remove}>
        Usuń
      </Button>
    </div>
  )
}

function MenuCard({ venueId }: { venueId: number }) {
  const [items, setItems] = React.useState<MenuItem[] | null>(null)
  const [message, setMessage] = React.useState<Message>(null)

  const load = React.useCallback(() => {
    api<Venue>(`/venues/${venueId}`).then((v) => setItems(v.menu))
  }, [venueId])

  React.useEffect(load, [load])

  const changed = () => {
    setMessage({ ok: true, text: "Zapisano menu." })
    load()
  }

  async function add(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const formEl = e.currentTarget
    const form = new FormData(formEl)
    try {
      await api(`/venues/${venueId}/menu-items`, {
        method: "POST",
        body: JSON.stringify({
          name: form.get("name"),
          price: form.get("price"),
        }),
      })
      formEl.reset()
      changed()
    } catch (err) {
      setMessage({ ok: false, text: (err as Error).message })
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Menu</CardTitle>
        <CardDescription>
          Nowa pozycja zapisuje się od razu po kliknięciu „Dodaj”. Aby zmienić
          istniejącą, popraw nazwę lub cenę i kliknij „Zapisz”.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {items?.length === 0 && (
          <span className="text-sm text-muted-foreground">
            Menu jest puste.
          </span>
        )}
        {items?.map((item) => (
          // key includes values so the row resets after a reload
          <MenuRow
            key={`${item.id}-${item.name}-${item.price}`}
            venueId={venueId}
            item={item}
            onChanged={changed}
            onError={(text) => setMessage({ ok: false, text })}
          />
        ))}
        <form onSubmit={add} className="flex items-center gap-2">
          <Input
            name="name"
            aria-label="Nowa pozycja"
            placeholder="Nowa pozycja"
            required
            minLength={2}
            maxLength={150}
          />
          <Input
            name="price"
            aria-label="Cena (zł)"
            placeholder="Cena"
            type="number"
            step="0.01"
            min="0.01"
            required
            className="w-28"
          />
          <Button type="submit" size="sm">
            Dodaj
          </Button>
        </form>
        <Feedback message={message} />
      </CardContent>
    </Card>
  )
}

export default function EditVenuePage() {
  const { id } = useParams<{ id: string }>()
  const [venue, setVenue] = React.useState<Venue | null>(null)
  const [error, setError] = React.useState<string | null>(null)

  React.useEffect(() => {
    api<Venue>(`/venues/${id}`)
      .then(setVenue)
      .catch((e) => setError(e.message))
  }, [id])

  if (error)
    return (
      <Alert variant="destructive">
        <AlertDescription>{error}</AlertDescription>
      </Alert>
    )
  if (!venue) return <Skeleton className="h-64" />
  if (!venue.can_edit)
    return (
      <Alert variant="destructive">
        <AlertDescription>
          Możesz edytować tylko lokale przypisane do Ciebie.
        </AlertDescription>
      </Alert>
    )

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-1">
        <Link
          href={`/venues/${venue.id}`}
          className="text-sm text-muted-foreground hover:underline"
        >
          ← {venue.name}
        </Link>
        <h1 className="font-heading text-2xl font-semibold">Edycja lokalu</h1>
      </div>
      <HoursCard venue={venue} />
      <MenuCard venueId={venue.id} />
    </div>
  )
}
