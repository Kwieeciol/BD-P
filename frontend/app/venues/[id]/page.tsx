"use client"

import * as React from "react"
import Link from "next/link"
import { useParams } from "next/navigation"

import { api, CATEGORIES, type Paginated, type Review, type Venue } from "@/lib/api"
import { ReviewForm } from "@/components/review-form"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Empty, EmptyHeader, EmptyTitle } from "@/components/ui/empty"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"

const DAYS = ["Nd", "Pn", "Wt", "Śr", "Cz", "Pt", "Sb"]

export default function VenuePage() {
  const { id } = useParams<{ id: string }>()
  const [venue, setVenue] = React.useState<Venue | null>(null)
  const [reviews, setReviews] = React.useState<Review[]>([])
  const [error, setError] = React.useState<string | null>(null)

  const load = React.useCallback(() => {
    api<Venue>(`/venues/${id}`)
      .then(setVenue)
      .catch((e) => setError(e.message))
    api<Paginated<Review>>(`/venues/${id}/reviews?page_size=50`)
      .then((d) => setReviews(d.items))
      .catch(() => {})
  }, [id])

  React.useEffect(load, [load])

  if (error)
    return (
      <Alert variant="destructive">
        <AlertDescription>{error}</AlertDescription>
      </Alert>
    )
  if (!venue) return <Skeleton className="h-64" />

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-1">
        <Link
          href={`/cities/${venue.city.id}`}
          className="text-sm text-muted-foreground hover:underline"
        >
          ← {venue.city.name}
        </Link>
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="font-heading text-2xl font-semibold">{venue.name}</h1>
          <Badge variant={venue.is_open_now ? "default" : "secondary"}>
            {venue.is_open_now ? "Otwarte teraz" : "Zamknięte"}
          </Badge>
        </div>
        <p className="text-muted-foreground">{venue.address}</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Oceny</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-1 text-sm">
            <div className="flex justify-between font-medium">
              <span>Indeks kebaba</span>
              <span>{venue.has_enough_reviews ? venue.kebab_index : "–"}</span>
            </div>
            {CATEGORIES.map((c) => (
              <div key={c.key} className="flex justify-between">
                <span className="text-muted-foreground">{c.label}</span>
                <span>{venue.category_averages[c.key] ?? "–"}</span>
              </div>
            ))}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Godziny otwarcia</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-1 text-sm">
            {venue.opening_hours.length === 0 && (
              <span className="text-muted-foreground">Brak danych</span>
            )}
            {venue.opening_hours.map((h) => (
              <div key={h.day_of_week} className="flex justify-between">
                <span className="text-muted-foreground">{DAYS[h.day_of_week]}</span>
                <span>
                  {h.open_time}–{h.close_time}
                </span>
              </div>
            ))}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Menu</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-1 text-sm">
            {venue.menu.length === 0 && (
              <span className="text-muted-foreground">Brak danych</span>
            )}
            {venue.menu.map((m) => (
              <div key={m.id} className="flex justify-between gap-2">
                <span className="truncate">{m.name}</span>
                <span>{m.price} zł</span>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <ReviewForm venueId={venue.id} onCreated={load} />

      <Separator />

      <div className="flex flex-col gap-3">
        <h2 className="font-heading text-xl font-semibold">
          Opinie ({venue.review_count})
        </h2>
        {reviews.length === 0 ? (
          <Empty>
            <EmptyHeader>
              <EmptyTitle>Brak opinii</EmptyTitle>
            </EmptyHeader>
          </Empty>
        ) : (
          reviews.map((r) => (
            <Card key={r.id}>
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <span>{r.author.display_name}</span>
                  <Badge variant="secondary">{r.average} / 5</Badge>
                </CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col gap-2 text-sm">
                {r.comment && <p>{r.comment}</p>}
                <p className="text-xs text-muted-foreground">
                  {CATEGORIES.map((c) => `${c.label} ${r.scores[c.key]}`).join(" · ")}
                  {" · "}
                  {new Date(r.created_at).toLocaleDateString("pl-PL")}
                </p>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  )
}
