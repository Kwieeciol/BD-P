"use client"

import * as React from "react"
import Link from "next/link"
import { useParams } from "next/navigation"

import {
  api,
  CATEGORIES,
  DAYS,
  type Paginated,
  type Review,
  type Venue,
} from "@/lib/api"
import { Pager } from "@/components/pager"
import { ReviewCard } from "@/components/review-card"
import { ReviewForm } from "@/components/review-form"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { buttonVariants } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@/components/ui/empty"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"

const REVIEWS_PAGE_SIZE = 10

export default function VenuePage() {
  const { id } = useParams<{ id: string }>()
  const [venue, setVenue] = React.useState<Venue | null>(null)
  const [reviews, setReviews] = React.useState<Review[]>([])
  const [sort, setSort] = React.useState("newest")
  const [page, setPage] = React.useState(1)
  const [total, setTotal] = React.useState(0)
  const [error, setError] = React.useState<string | null>(null)

  const load = React.useCallback(() => {
    api<Venue>(`/venues/${id}`)
      .then(setVenue)
      .catch((e) => setError(e.message))
    api<Paginated<Review>>(
      `/venues/${id}/reviews?page=${page}&page_size=${REVIEWS_PAGE_SIZE}&sort=${sort}`
    )
      .then((d) => {
        setReviews(d.items)
        setTotal(d.total)
      })
      .catch(() => {})
  }, [id, sort, page])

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
        {venue.can_edit && (
          <Link
            href={`/venues/${venue.id}/edit`}
            className={buttonVariants({
              variant: "outline",
              size: "sm",
              className: "mt-2 w-fit",
            })}
          >
            Edytuj godziny i menu
          </Link>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Oceny</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-1 text-sm">
            <div className="flex justify-between font-medium">
              <span>Kebab Index</span>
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
                <span className="text-muted-foreground">
                  {DAYS[h.day_of_week]}
                </span>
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
        <div className="flex items-center justify-between gap-4">
          <h2 className="font-heading text-xl font-semibold">
            Opinie ({venue.review_count})
          </h2>
          <NativeSelect
            size="sm"
            aria-label="Sortowanie opinii"
            value={sort}
            onChange={(e) => {
              setPage(1)
              setSort(e.target.value)
            }}
          >
            <NativeSelectOption value="newest">Najnowsze</NativeSelectOption>
            <NativeSelectOption value="highest">
              Najwyżej oceniane
            </NativeSelectOption>
            <NativeSelectOption value="lowest">
              Najniżej oceniane
            </NativeSelectOption>
          </NativeSelect>
        </div>
        {reviews.length === 0 ? (
          <Empty>
            <EmptyHeader>
              <EmptyTitle>Brak opinii</EmptyTitle>
              <EmptyDescription>
                Ten lokal nie ma jeszcze ocen.
              </EmptyDescription>
            </EmptyHeader>
          </Empty>
        ) : (
          reviews.map((r) => (
            <ReviewCard key={r.id} review={r} onDeleted={load} />
          ))
        )}
        <Pager
          page={page}
          total={total}
          pageSize={REVIEWS_PAGE_SIZE}
          onChange={setPage}
        />
      </div>
    </div>
  )
}
