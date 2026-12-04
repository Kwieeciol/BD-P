"use client"

import * as React from "react"
import Link from "next/link"

import { api, plural, type City, type Paginated } from "@/lib/api"
import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
  CardAction,
} from "@/components/ui/card"
import { Empty, EmptyHeader, EmptyTitle } from "@/components/ui/empty"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"

export default function HomePage() {
  const [q, setQ] = React.useState("")
  const [cities, setCities] = React.useState<City[] | null>(null)

  React.useEffect(() => {
    const params = new URLSearchParams({ page_size: "100" })
    if (q.trim()) params.set("q", q.trim())
    const t = setTimeout(() => {
      api<Paginated<City>>(`/cities?${params}`)
        .then((d) => setCities(d.items))
        .catch(() => setCities([]))
    }, 250)
    return () => clearTimeout(t)
  }, [q])

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-1">
        <h1 className="font-heading text-2xl font-semibold">Miasta</h1>
        <p className="text-muted-foreground">
          Wybierz miasto, aby zobaczyć ranking kebabów.
        </p>
      </div>
      <Input
        placeholder="Szukaj miasta..."
        value={q}
        onChange={(e) => setQ(e.target.value)}
        aria-label="Szukaj miasta"
      />
      {cities === null ? (
        <div className="grid gap-3 sm:grid-cols-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-20" />
          ))}
        </div>
      ) : cities.length === 0 ? (
        <Empty>
          <EmptyHeader>
            <EmptyTitle>Nie znaleziono miast</EmptyTitle>
          </EmptyHeader>
        </Empty>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2">
          {cities.map((c) => (
            <Link key={c.id} href={`/cities/${c.id}`}>
              <Card className="transition-colors hover:bg-muted/50">
                <CardHeader>
                  <CardTitle>{c.name}</CardTitle>
                  <CardDescription>{c.voivodeship}</CardDescription>
                  <CardAction>
                    <Badge variant="secondary">
                      {plural(c.count, "lokal", "lokale", "lokali")}
                    </Badge>
                  </CardAction>
                </CardHeader>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
