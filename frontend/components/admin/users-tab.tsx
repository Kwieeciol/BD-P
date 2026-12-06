"use client"

import * as React from "react"

import { api, type Paginated } from "@/lib/api"
import { PAGE_SIZE, Pager } from "@/components/pager"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"

type AdminUser = {
  id: number
  email: string
  display_name: string
  role: string
  is_active: boolean
  review_count: number
  owned_venue_ids: number[]
}

const ROLE_LABELS: Record<string, string> = {
  user: "Użytkownik",
  owner: "Właściciel",
  admin: "Administrator",
}

export function UsersTab({ currentUserId }: { currentUserId: number }) {
  const [q, setQ] = React.useState("")
  const [users, setUsers] = React.useState<AdminUser[]>([])
  const [page, setPage] = React.useState(1)
  const [total, setTotal] = React.useState(0)
  const [error, setError] = React.useState<string | null>(null)

  const load = React.useCallback(() => {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(PAGE_SIZE),
    })
    if (q.trim()) params.set("q", q.trim())
    api<Paginated<AdminUser>>(`/admin/users?${params}`)
      .then((d) => {
        setUsers(d.items)
        setTotal(d.total)
        setError(null)
      })
      .catch((e) => setError(e.message))
  }, [q, page])

  React.useEffect(() => {
    const t = setTimeout(load, 250)
    return () => clearTimeout(t)
  }, [load])

  async function update(
    id: number,
    patch: { role?: string; is_active?: boolean }
  ) {
    try {
      await api(`/admin/users/${id}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      })
      load()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <Input
        placeholder="Szukaj po e-mailu lub nazwie..."
        aria-label="Szukaj użytkowników"
        value={q}
        onChange={(e) => {
          setPage(1)
          setQ(e.target.value)
        }}
      />
      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-12">ID</TableHead>
            <TableHead>Użytkownik</TableHead>
            <TableHead>Rola</TableHead>
            <TableHead>Status</TableHead>
            <TableHead className="text-right">Akcje</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {users.map((u) => {
            const isSelf = u.id === currentUserId
            return (
              <TableRow key={u.id}>
                <TableCell>{u.id}</TableCell>
                <TableCell>
                  <div className="font-medium">{u.display_name}</div>
                  <div className="text-xs text-muted-foreground">
                    {u.email} · opinii: {u.review_count}
                    {u.owned_venue_ids.length > 0 &&
                      ` · lokale: ${u.owned_venue_ids.join(", ")}`}
                  </div>
                </TableCell>
                <TableCell>
                  <NativeSelect
                    size="sm"
                    aria-label={`Rola użytkownika ${u.display_name}`}
                    value={u.role}
                    disabled={isSelf}
                    onChange={(e) => update(u.id, { role: e.target.value })}
                  >
                    {Object.entries(ROLE_LABELS).map(([value, label]) => (
                      <NativeSelectOption key={value} value={value}>
                        {label}
                      </NativeSelectOption>
                    ))}
                  </NativeSelect>
                </TableCell>
                <TableCell>
                  <Badge variant={u.is_active ? "secondary" : "destructive"}>
                    {u.is_active ? "Aktywny" : "Nieaktywny"}
                  </Badge>
                </TableCell>
                <TableCell className="text-right">
                  {!isSelf && (
                    <Button
                      size="sm"
                      variant={u.is_active ? "destructive" : "outline"}
                      onClick={() => update(u.id, { is_active: !u.is_active })}
                    >
                      {u.is_active ? "Dezaktywuj" : "Aktywuj"}
                    </Button>
                  )}
                </TableCell>
              </TableRow>
            )
          })}
        </TableBody>
      </Table>
      <Pager page={page} total={total} onChange={setPage} />
    </div>
  )
}
