"use client"

import * as React from "react"
import Link from "next/link"
import { useParams } from "next/navigation"

import { api, type Paginated, type RankingItem } from "@/lib/api"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"

type Ranking = Paginated<RankingItem> & {
  min_reviews: number
  city: { id: number; name: string }
}

export default function CityPage() {
  const { id } = useParams<{ id: string }>()
  const [data, setData] = React.useState<Ranking | null>(null)
  const [error, setError] = React.useState<string | null>(null)

  React.useEffect(() => {
    api<Ranking>(`/rankings?city_id=${id}&page_size=100`)
      .then(setData)
      .catch((e) => setError(e.message))
  }, [id])

  if (error)
    return (
      <Alert variant="destructive">
        <AlertDescription>{error}</AlertDescription>
      </Alert>
    )
  if (!data) return <Skeleton className="h-64" />

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-1">
        <Link href="/" className="text-sm text-muted-foreground hover:underline">
          ← Wszystkie miasta
        </Link>
        <h1 className="font-heading text-2xl font-semibold">{data.city.name}</h1>
        <p className="text-muted-foreground">
          Lokal trafia do rankingu po zebraniu co najmniej {data.min_reviews}{" "}
          opinii.
        </p>
      </div>
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-12">#</TableHead>
            <TableHead>Lokal</TableHead>
            <TableHead className="text-right">Indeks kebaba</TableHead>
            <TableHead className="text-right">Opinie</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.items.map((item) => (
            <TableRow key={item.venue.id}>
              <TableCell>{item.has_enough_reviews ? item.rank : "–"}</TableCell>
              <TableCell>
                <Link href={`/venues/${item.venue.id}`} className="font-medium hover:underline">
                  {item.venue.name}
                </Link>
                <div className="text-xs text-muted-foreground">{item.venue.address}</div>
              </TableCell>
              <TableCell className="text-right">
                {item.has_enough_reviews ? (
                  item.kebab_index
                ) : (
                  <Badge variant="outline">Poza rankingiem</Badge>
                )}
              </TableCell>
              <TableCell className="text-right">{item.review_count}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}
