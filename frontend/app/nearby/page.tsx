"use client"

import * as React from "react"
import Link from "next/link"
import { LocateFixedIcon } from "lucide-react"

import { api, type Paginated } from "@/lib/api"
import { PAGE_SIZE, Pager } from "@/components/pager"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardAction,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@/components/ui/empty"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { Spinner } from "@/components/ui/spinner"

type OpenVenue = {
  id: number
  name: string
  address: string
  distance_m: number
  kebab_index: number
  has_enough_reviews: boolean
  open_until: string
  closes_after_midnight: boolean
}

const RADII = [1, 2, 5, 10, 25, 50]

function formatDistance(m: number) {
  return m < 1000 ? `${Math.round(m)} m` : `${(m / 1000).toFixed(1)} km`
}

export default function NearbyPage() {
  const [coords, setCoords] = React.useState<{
    lat: number
    lng: number
  } | null>(null)
  const [radius, setRadiusValue] = React.useState(2)
  const [sort, setSortValue] = React.useState("distance")
  const [page, setPage] = React.useState(1)
  const [total, setTotal] = React.useState(0)
  const [venues, setVenues] = React.useState<OpenVenue[] | null>(null)

  // Changing a filter starts again from the first page.
  const setRadius = (r: number) => {
    setPage(1)
    setRadiusValue(r)
  }
  const setSort = (s: string) => {
    setPage(1)
    setSortValue(s)
  }
  const [locating, setLocating] = React.useState(false)
  const [error, setError] = React.useState<string | null>(null)

  function locate() {
    if (!navigator.geolocation) {
      setError("Twoja przeglądarka nie obsługuje lokalizacji.")
      return
    }
    setLocating(true)
    setError(null)
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false)
        setPage(1)
        setCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude })
      },
      () => {
        setLocating(false)
        setError(
          "Nie udało się pobrać lokalizacji. Zezwól przeglądarce na jej użycie."
        )
      }
    )
  }

  React.useEffect(() => {
    if (!coords) return
    const params = new URLSearchParams({
      lat: String(coords.lat),
      lng: String(coords.lng),
      radius_km: String(radius),
      sort,
      page: String(page),
      page_size: String(PAGE_SIZE),
    })
    api<Paginated<OpenVenue>>(`/venues/open-now?${params}`)
      .then((d) => {
        setVenues(d.items)
        setTotal(d.total)
      })
      .catch((e) => setError(e.message))
  }, [coords, radius, sort, page])

  const nextRadius = RADII.find((r) => r > radius)

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-1">
        <h1 className="font-heading text-2xl font-semibold">
          Otwarte w pobliżu
        </h1>
        <p className="text-muted-foreground">
          Lokale otwarte teraz w okolicy, także te czynne po północy.
        </p>
      </div>

      <FieldGroup className="flex-row flex-wrap items-end gap-4">
        <Button onClick={locate} disabled={locating}>
          {locating ? (
            <Spinner data-icon="inline-start" />
          ) : (
            <LocateFixedIcon data-icon="inline-start" />
          )}
          {coords ? "Odśwież lokalizację" : "Użyj mojej lokalizacji"}
        </Button>
        <Field className="w-fit">
          <FieldLabel htmlFor="radius">Promień</FieldLabel>
          <NativeSelect
            id="radius"
            value={radius}
            onChange={(e) => setRadius(Number(e.target.value))}
          >
            {RADII.map((r) => (
              <NativeSelectOption key={r} value={r}>
                {r} km
              </NativeSelectOption>
            ))}
          </NativeSelect>
        </Field>
        <Field className="w-fit">
          <FieldLabel htmlFor="sort">Sortuj</FieldLabel>
          <NativeSelect
            id="sort"
            value={sort}
            onChange={(e) => setSort(e.target.value)}
          >
            <NativeSelectOption value="distance">Odległość</NativeSelectOption>
            <NativeSelectOption value="rating">Ocena</NativeSelectOption>
            <NativeSelectOption value="name">Nazwa</NativeSelectOption>
          </NativeSelect>
        </Field>
      </FieldGroup>

      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {!coords ? (
        <Empty>
          <EmptyHeader>
            <EmptyTitle>Udostępnij lokalizację</EmptyTitle>
            <EmptyDescription>
              Kliknij „Użyj mojej lokalizacji”, aby znaleźć otwarte lokale w
              pobliżu.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : venues === null ? (
        <Spinner />
      ) : venues.length === 0 ? (
        <Empty>
          <EmptyHeader>
            <EmptyTitle>
              Brak otwartych lokali w promieniu {radius} km
            </EmptyTitle>
            {nextRadius && (
              <EmptyDescription>Spróbuj zwiększyć promień.</EmptyDescription>
            )}
          </EmptyHeader>
          {nextRadius && (
            <EmptyContent>
              <Button variant="outline" onClick={() => setRadius(nextRadius)}>
                Szukaj w promieniu {nextRadius} km
              </Button>
            </EmptyContent>
          )}
        </Empty>
      ) : (
        <div className="flex flex-col gap-3">
          {venues.map((v) => (
            <Link key={v.id} href={`/venues/${v.id}`}>
              <Card className="transition-colors hover:bg-muted/50">
                <CardHeader>
                  <CardTitle>{v.name}</CardTitle>
                  <CardDescription>
                    {v.address} · {formatDistance(v.distance_m)} · otwarte do{" "}
                    {v.open_until}
                  </CardDescription>
                  <CardAction>
                    {v.has_enough_reviews ? (
                      <Badge>Kebab Index {v.kebab_index}</Badge>
                    ) : (
                      <Badge variant="outline">Za mało ocen</Badge>
                    )}
                  </CardAction>
                </CardHeader>
              </Card>
            </Link>
          ))}
          <Pager page={page} total={total} onChange={setPage} />
        </div>
      )}
    </div>
  )
}
