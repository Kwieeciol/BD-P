"use client"

import * as React from "react"

import { api, CATEGORIES, type Review } from "@/lib/api"
import { useAuth } from "@/hooks/use-auth"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field"
import { Textarea } from "@/components/ui/textarea"

export function ReviewCard({
  review,
  onDeleted,
}: {
  review: Review
  onDeleted: () => void
}) {
  const { user } = useAuth()
  const [reporting, setReporting] = React.useState(false)
  const [reason, setReason] = React.useState("")
  const [message, setMessage] = React.useState<{
    ok: boolean
    text: string
  } | null>(null)

  const isAuthor = user?.id === review.author.id
  const canDelete = isAuthor || user?.role === "admin"
  const canReport = !!user && !isAuthor

  async function report(e: React.FormEvent) {
    e.preventDefault()
    try {
      await api(`/reviews/${review.id}/reports`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      })
      setReporting(false)
      setReason("")
      setMessage({
        ok: true,
        text: "Dziękujemy, zgłoszenie trafi do moderacji.",
      })
    } catch (err) {
      setMessage({ ok: false, text: (err as Error).message })
    }
  }

  async function remove() {
    if (!confirm("Usunąć tę opinię?")) return
    try {
      await api(`/reviews/${review.id}`, { method: "DELETE" })
      onDeleted()
    } catch (err) {
      setMessage({ ok: false, text: (err as Error).message })
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <span>{review.author.display_name}</span>
          <Badge variant="secondary">{review.average} / 5</Badge>
        </CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-2 text-sm">
        {review.comment && <p>{review.comment}</p>}
        <p className="text-xs text-muted-foreground">
          {CATEGORIES.map((c) => `${c.label} ${review.scores[c.key]}`).join(
            " · "
          )}
          {" · "}
          {new Date(review.created_at).toLocaleDateString("pl-PL")}
        </p>
        {reporting && (
          <form onSubmit={report} className="flex flex-col gap-2">
            <Field>
              <FieldLabel htmlFor={`reason-${review.id}`}>
                Powód zgłoszenia
              </FieldLabel>
              <Textarea
                id={`reason-${review.id}`}
                required
                minLength={10}
                maxLength={500}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              />
              <FieldDescription>Od 10 do 500 znaków.</FieldDescription>
            </Field>
            <div className="flex gap-2">
              <Button type="submit" size="sm">
                Wyślij zgłoszenie
              </Button>
              <Button
                type="button"
                size="sm"
                variant="ghost"
                onClick={() => setReporting(false)}
              >
                Anuluj
              </Button>
            </div>
          </form>
        )}
        {message && (
          <Alert variant={message.ok ? "default" : "destructive"}>
            <AlertDescription>{message.text}</AlertDescription>
          </Alert>
        )}
      </CardContent>
      {(canReport || canDelete) && !reporting && (
        <CardFooter className="gap-2">
          {canReport && (
            <Button
              size="xs"
              variant="ghost"
              onClick={() => setReporting(true)}
            >
              Zgłoś
            </Button>
          )}
          {canDelete && (
            <Button size="xs" variant="destructive" onClick={remove}>
              Usuń
            </Button>
          )}
        </CardFooter>
      )}
    </Card>
  )
}
