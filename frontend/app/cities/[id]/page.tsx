"use client"

import * as React from "react"
import Link from "next/link"
import { useParams } from "next/navigation"

import { api, CATEGORIES, type Paginated, type RankingItem } from "@/lib/api"
import { PAGE_SIZE, Pager } from "@/components/pager"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@/components/ui/empty"
import { Field, FieldLabel } from "@/components/ui/field"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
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

type CategoryRanking = {
  city: { id: number; name: string }
  min_reviews: number
  total: number
  items: {
    rank: number
    venue: { id: number; name: string; address: string }
    category_average: number
    category_index: number
    review_count: number
  }[]
}

// Unified row so one table renders both the overall and the category ranking.
type Row = {
  rank: number | null
  venue: { id: number; name: string; address: string }
  score: number | null
  extra?: string
  review_count: number
}

export default function CityPage() {
  const { id } = useParams<{ id: string }>()
  const [category, setCategory] = React.useState("")
  const [city, setCity] = React.useState<{
    name: string
    min_reviews: number
  } | null>(null)
  const [rows, setRows] = React.useState<Row[] | null>(null)
  const [page, setPage] = React.useState(1)
  const [total, setTotal] = React.useState(0)
  const [error, setError] = React.useState<string | null>(null)

  React.useEffect(() => {
    const paging = `city_id=${id}&page=${page}&page_size=${PAGE_SIZE}`
    const request = category
      ? api<CategoryRanking>(`/rankings/categories/${category}?${paging}`).then(
          (d) => {
          setCity({ name: d.city.name, min_reviews: d.min_reviews })
          setTotal(d.total)
          return d.items.map<Row>((i) => ({
            rank: i.rank,
            venue: i.venue,
            score: i.category_index,
            extra: `średnia ${i.category_average}`,
            review_count: i.review_count,
          }))
        })
      : api<Ranking>(`/rankings?${paging}`).then((d) => {
          setCity({ name: d.city.name, min_reviews: d.min_reviews })
          setTotal(d.total)
          return d.items.map<Row>((i) => ({
            rank: i.has_enough_reviews ? i.rank : null,
            venue: i.venue,
            score: i.has_enough_reviews ? i.kebab_index : null,
            review_count: i.review_count,
          }))
        })
    request.then(setRows).catch((e) => setError(e.message))
  }, [id, category, page])

  if (error)
    return (
      <Alert variant="destructive">
        <AlertDescription>{error}</AlertDescription>
      </Alert>
    )
  if (!city || !rows) return <Skeleton className="h-64" />

  const categoryLabel = CATEGORIES.find((c) => c.key === category)?.label

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-1">
        <Link
          href="/"
          className="text-sm text-muted-foreground hover:underline"
        >
          ← Wszystkie miasta
        </Link>
        <h1 className="font-heading text-2xl font-semibold">{city.name}</h1>
        <p className="text-muted-foreground">
          Lokal trafia do rankingu po zebraniu co najmniej {city.min_reviews}{" "}
          opinii.
        </p>
      </div>
      <Field orientation="horizontal" className="w-fit">
        <FieldLabel htmlFor="category">Ranking</FieldLabel>
        <NativeSelect
          id="category"
          value={category}
          onChange={(e) => {
            setRows(null)
            setPage(1)
            setCategory(e.target.value)
          }}
        >
          <NativeSelectOption value="">Ogólny (Kebab Index)</NativeSelectOption>
          {CATEGORIES.map((c) => (
            <NativeSelectOption key={c.key} value={c.key}>
              {c.label}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </Field>
      {rows.length === 0 ? (
        <Empty>
          <EmptyHeader>
            <EmptyTitle>Brak lokali w tym rankingu</EmptyTitle>
            {category && (
              <EmptyDescription>
                Żaden lokal nie ma jeszcze {city.min_reviews} ocen w tej
                kategorii.
              </EmptyDescription>
            )}
          </EmptyHeader>
        </Empty>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-12">#</TableHead>
              <TableHead>Lokal</TableHead>
              <TableHead className="text-right">
                {categoryLabel ? `${categoryLabel} (0–100)` : "Kebab Index"}
              </TableHead>
              <TableHead className="text-right">Opinie</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map((row) => (
              <TableRow key={row.venue.id}>
                <TableCell>{row.rank ?? "–"}</TableCell>
                <TableCell>
                  <Link
                    href={`/venues/${row.venue.id}`}
                    className="font-medium hover:underline"
                  >
                    {row.venue.name}
                  </Link>
                  <div className="text-xs text-muted-foreground">
                    {row.venue.address}
                  </div>
                </TableCell>
                <TableCell className="text-right">
                  {row.score === null ? (
                    <Badge variant="outline">Za mało ocen</Badge>
                  ) : (
                    <>
                      {row.score}
                      {row.extra && (
                        <div className="text-xs text-muted-foreground">
                          {row.extra}
                        </div>
                      )}
                    </>
                  )}
                </TableCell>
                <TableCell className="text-right">{row.review_count}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
      <Pager
        page={page}
        total={total}
        onChange={(p) => {
          setRows(null)
          setPage(p)
        }}
      />
    </div>
  )
}
