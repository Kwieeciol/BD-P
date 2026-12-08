"use client"

import * as React from "react"
import Link from "next/link"

import { api, type Paginated } from "@/lib/api"
import { PAGE_SIZE, Pager } from "@/components/pager"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Empty, EmptyHeader, EmptyTitle } from "@/components/ui/empty"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"

type Report = {
  id: number
  status: string
  reason: string
  created_at: string
  reporter: { id: number; display_name: string }
  review: {
    id: number
    comment: string | null
    author: { id: number; display_name: string }
    venue: { id: number; name: string }
  }
  report_count_for_review: number
}

const STATUS_LABELS: Record<string, string> = {
  pending: "Oczekujące",
  accepted: "Zaakceptowane",
  rejected: "Odrzucone",
  all: "Wszystkie",
}

export function ReportsTab() {
  const [status, setStatus] = React.useState("pending")
  const [reports, setReports] = React.useState<Report[]>([])
  const [page, setPage] = React.useState(1)
  const [total, setTotal] = React.useState(0)
  const [error, setError] = React.useState<string | null>(null)

  const load = React.useCallback(() => {
    api<Paginated<Report>>(
      `/admin/reports?status=${status}&page=${page}&page_size=${PAGE_SIZE}`
    )
      .then((d) => {
        setReports(d.items)
        setTotal(d.total)
        setError(null)
      })
      // The backend answers 404 when there are no reports at all.
      .catch((e) => {
        if (e.status !== 404) return setError(e.message)
        setReports([])
        setTotal(0)
      })
  }, [status, page])

  React.useEffect(load, [load])

  async function resolve(id: number, decision: "accepted" | "rejected") {
    try {
      await api(`/admin/reports/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ decision }),
      })
      load()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between gap-4">
        <p className="text-muted-foreground">
          Zaakceptowanie zgłoszenia ukrywa opinię.
        </p>
        <NativeSelect
          aria-label="Status zgłoszeń"
          value={status}
          onChange={(e) => {
            setPage(1)
            setStatus(e.target.value)
          }}
        >
          {Object.entries(STATUS_LABELS).map(([value, label]) => (
            <NativeSelectOption key={value} value={value}>
              {label}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </div>
      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
      {error ? null : reports.length === 0 ? (
        <Empty>
          <EmptyHeader>
            <EmptyTitle>Brak zgłoszeń</EmptyTitle>
          </EmptyHeader>
        </Empty>
      ) : (
        <Table className="text-base">
          <TableHeader>
            <TableRow>
              <TableHead>Opinia</TableHead>
              <TableHead>Powód</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Akcje</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {reports.map((r) => (
              <TableRow key={r.id}>
                <TableCell className="max-w-md whitespace-normal">
                  <Link
                    href={`/venues/${r.review.venue.id}`}
                    className="font-medium hover:underline"
                  >
                    {r.review.venue.name}
                  </Link>
                  <div className="mt-1 text-sm text-muted-foreground">
                    {r.review.author.display_name}:{" "}
                    {r.review.comment ?? "(bez komentarza)"}
                  </div>
                </TableCell>
                <TableCell className="max-w-xs whitespace-normal">
                  {r.reason}
                  <div className="mt-1 text-sm text-muted-foreground">
                    Zgłosił(a): {r.reporter.display_name}
                    {r.report_count_for_review > 0 &&
                      ` · oczekujące zgłoszenia tej opinii: ${r.report_count_for_review}`}
                  </div>
                </TableCell>
                <TableCell>
                  <Badge
                    variant={r.status === "pending" ? "default" : "secondary"}
                  >
                    {STATUS_LABELS[r.status] ?? r.status}
                  </Badge>
                </TableCell>
                <TableCell className="text-right">
                  {r.status === "pending" && (
                    <div className="flex justify-end gap-2">
                      <Button
                        size="sm"
                        onClick={() => resolve(r.id, "accepted")}
                      >
                        Zaakceptuj
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => resolve(r.id, "rejected")}
                      >
                        Odrzuć
                      </Button>
                    </div>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
      <Pager page={page} total={total} onChange={setPage} />
    </div>
  )
}
