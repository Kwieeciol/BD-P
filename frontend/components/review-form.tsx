"use client"

import * as React from "react"
import Link from "next/link"

import { api, CATEGORIES, type Badge, type Scores } from "@/lib/api"
import { useAuth } from "@/hooks/use-auth"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"

const DEFAULT_SCORES: Scores = {
  sauce: 5,
  meat: 5,
  portion: 5,
  cleanliness: 5,
  survival: 5,
}

export function ReviewForm({
  venueId,
  onCreated,
}: {
  venueId: number
  onCreated: () => void
}) {
  const { user } = useAuth()
  const [scores, setScores] = React.useState<Scores>(DEFAULT_SCORES)
  const [comment, setComment] = React.useState("")
  const [pending, setPending] = React.useState(false)
  const [error, setError] = React.useState<string | null>(null)
  const [done, setDone] = React.useState(false)
  const [newBadges, setNewBadges] = React.useState<Badge[]>([])

  if (!user)
    return (
      <Alert>
        <AlertDescription>
          <Link href="/login" className="underline">
            Zaloguj się
          </Link>
          , aby dodać opinię.
        </AlertDescription>
      </Alert>
    )

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setPending(true)
    setError(null)
    setDone(false)
    try {
      const res = await api<{ new_badges: Badge[] }>(
        `/venues/${venueId}/reviews`,
        {
          method: "POST",
          body: JSON.stringify({ comment: comment || null, scores }),
        }
      )
      setNewBadges(res.new_badges)
      setDone(true)
      setComment("")
      setScores(DEFAULT_SCORES)
      onCreated()
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setPending(false)
    }
  }

  return (
    <Card>
      <form onSubmit={submit} className="contents">
        <CardHeader>
          <CardTitle>Dodaj opinię</CardTitle>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
              {CATEGORIES.map((c) => (
                <Field key={c.key}>
                  <FieldLabel htmlFor={`score-${c.key}`}>{c.label}</FieldLabel>
                  <NativeSelect
                    id={`score-${c.key}`}
                    value={scores[c.key]}
                    onChange={(e) =>
                      setScores({ ...scores, [c.key]: Number(e.target.value) })
                    }
                  >
                    {[5, 4, 3, 2, 1].map((n) => (
                      <NativeSelectOption key={n} value={n}>
                        {n}
                      </NativeSelectOption>
                    ))}
                  </NativeSelect>
                </Field>
              ))}
            </div>
            <Field>
              <FieldLabel htmlFor="comment">Komentarz (opcjonalnie)</FieldLabel>
              <Textarea
                id="comment"
                maxLength={1000}
                value={comment}
                onChange={(e) => setComment(e.target.value)}
              />
            </Field>
            {error && (
              <Alert variant="destructive">
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}
            {done && (
              <Alert>
                <AlertDescription>
                  Dziękujemy, Twoja opinia została dodana.
                  {newBadges.map((b) => (
                    <div key={b.id}>
                      Nowa odznaka: <strong>{b.name}</strong> – {b.description}
                    </div>
                  ))}
                </AlertDescription>
              </Alert>
            )}
          </FieldGroup>
        </CardContent>
        <CardFooter>
          <Button type="submit" disabled={pending}>
            {pending && <Spinner data-icon="inline-start" />}
            Wyślij opinię
          </Button>
        </CardFooter>
      </form>
    </Card>
  )
}
