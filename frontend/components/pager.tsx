"use client"

import { ChevronLeftIcon, ChevronRightIcon } from "lucide-react"

import { Button } from "@/components/ui/button"

export const PAGE_SIZE = 20

// Previous/next paging for list endpoints that return page, page_size and total.
export function Pager({
  page,
  total,
  pageSize = PAGE_SIZE,
  onChange,
}: {
  page: number
  total: number
  pageSize?: number
  onChange: (page: number) => void
}) {
  const pages = Math.ceil(total / pageSize)
  if (pages <= 1) return null

  return (
    <div className="flex items-center justify-center gap-3 text-sm">
      <Button
        variant="outline"
        size="sm"
        disabled={page <= 1}
        onClick={() => onChange(page - 1)}
      >
        <ChevronLeftIcon data-icon="inline-start" />
        Poprzednia
      </Button>
      <span className="text-muted-foreground">
        Strona {page} z {pages}
      </span>
      <Button
        variant="outline"
        size="sm"
        disabled={page >= pages}
        onClick={() => onChange(page + 1)}
      >
        Następna
        <ChevronRightIcon data-icon="inline-end" />
      </Button>
    </div>
  )
}
