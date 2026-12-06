"use client"

import * as React from "react"
import Link from "next/link"

import {
  api,
  plural,
  type Badge as BadgeType,
  type City,
  type Paginated,
} from "@/lib/api"
import { useAuth } from "@/hooks/use-auth"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button, buttonVariants } from "@/components/ui/button"
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { Skeleton } from "@/components/ui/skeleton"
import { Textarea } from "@/components/ui/textarea"

type Me = {
  id: number
  email: string
  display_name: string
  role: "user" | "owner" | "admin"
  created_at: string
  profile: {
    home_city: { id: number; name: string } | null
    avatar_url: string | null
    bio: string | null
  }
  stats: { review_count: number }
  badges: (BadgeType & { awarded_at: string })[]
}

type MyVenue = {
  id: number
  name: string
  address: string
  city: { id: number; name: string }
  kebab_index: number
  review_count: number
}

const ROLE_LABELS = {
  user: "Użytkownik",
  owner: "Właściciel",
  admin: "Administrator",
}

function ProfileForm({ me, onSaved }: { me: Me; onSaved: () => void }) {
  const [cities, setCities] = React.useState<City[]>([])
  const [message, setMessage] = React.useState<{
    ok: boolean
    text: string
  } | null>(null)

  React.useEffect(() => {
    api<Paginated<City>>("/cities?page_size=100").then((d) =>
      setCities(d.items)
    )
  }, [])

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    // Empty inputs are sent as null (clears the field).
    const value = (key: string) => String(form.get(key) ?? "").trim() || null
    const homeCity = value("home_city_id")
    try {
      await api("/users/me/profile", {
        method: "PATCH",
        body: JSON.stringify({
          home_city_id: homeCity ? Number(homeCity) : null,
          avatar_url: value("avatar_url"),
          bio: value("bio"),
        }),
      })
      setMessage({ ok: true, text: "Zapisano profil." })
      onSaved()
    } catch (err) {
      setMessage({ ok: false, text: (err as Error).message })
    }
  }

  return (
    <Card>
      <form onSubmit={submit} className="contents">
        <CardHeader>
          <CardTitle>Edytuj profil</CardTitle>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field>
              <FieldLabel htmlFor="home_city_id">Miasto</FieldLabel>
              <NativeSelect
                id="home_city_id"
                name="home_city_id"
                defaultValue={me.profile.home_city?.id ?? ""}
                key={cities.length}
              >
                <NativeSelectOption value="">Nie wybrano</NativeSelectOption>
                {cities.map((c) => (
                  <NativeSelectOption key={c.id} value={c.id}>
                    {c.name}
                  </NativeSelectOption>
                ))}
              </NativeSelect>
            </Field>
            <Field>
              <FieldLabel htmlFor="avatar_url">Adres URL awatara</FieldLabel>
              <Input
                id="avatar_url"
                name="avatar_url"
                type="url"
                placeholder="https://..."
                maxLength={500}
                defaultValue={me.profile.avatar_url ?? ""}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="bio">O mnie</FieldLabel>
              <Textarea
                id="bio"
                name="bio"
                maxLength={500}
                defaultValue={me.profile.bio ?? ""}
              />
            </Field>
            {message && (
              <Alert variant={message.ok ? "default" : "destructive"}>
                <AlertDescription>{message.text}</AlertDescription>
              </Alert>
            )}
          </FieldGroup>
        </CardContent>
        <CardFooter>
          <Button type="submit">Zapisz</Button>
        </CardFooter>
      </form>
    </Card>
  )
}

function MyVenuesCard() {
  const [venues, setVenues] = React.useState<MyVenue[] | null>(null)

  React.useEffect(() => {
    api<{ items: MyVenue[] }>("/users/me/venues")
      .then((d) => setVenues(d.items))
      .catch(() => setVenues([]))
  }, [])

  return (
    <Card>
      <CardHeader>
        <CardTitle>Moje lokale</CardTitle>
        <CardDescription>Lokale, którymi zarządzasz.</CardDescription>
        <CardAction>
          <Link
            href="/venues/new"
            className={buttonVariants({ size: "sm", variant: "outline" })}
          >
            Dodaj lokal
          </Link>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-2 text-sm">
        {venues?.length === 0 && (
          <span className="text-muted-foreground">
            Nie masz jeszcze lokali. Prowadzisz kebab? Dodaj go!
          </span>
        )}
        {venues?.map((v) => (
          <div key={v.id} className="flex items-center justify-between gap-2">
            <div>
              <Link
                href={`/venues/${v.id}`}
                className="font-medium hover:underline"
              >
                {v.name}
              </Link>
              <div className="text-xs text-muted-foreground">
                {v.city.name}, {v.address} ·{" "}
                {plural(v.review_count, "opinia", "opinie", "opinii")}
              </div>
            </div>
            <Link href={`/venues/${v.id}/edit`} className="underline">
              Edytuj
            </Link>
          </div>
        ))}
      </CardContent>
    </Card>
  )
}

export default function ProfilePage() {
  const { user } = useAuth()
  const [me, setMe] = React.useState<Me | null>(null)
  const [error, setError] = React.useState<string | null>(null)

  const load = React.useCallback(() => {
    api<Me>("/users/me")
      .then(setMe)
      .catch((e) => setError(e.message))
  }, [])

  React.useEffect(() => {
    if (user) load()
  }, [user, load])

  if (!user)
    return (
      <Alert>
        <AlertDescription>
          <Link href="/login" className="underline">
            Zaloguj się
          </Link>
          , aby zobaczyć swój profil.
        </AlertDescription>
      </Alert>
    )
  if (error)
    return (
      <Alert variant="destructive">
        <AlertDescription>{error}</AlertDescription>
      </Alert>
    )
  if (!me) return <Skeleton className="h-64" />

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-1">
        <h1 className="font-heading text-2xl font-semibold">
          {me.display_name}
        </h1>
        <p className="text-muted-foreground">
          {me.email} · {ROLE_LABELS[me.role]} ·{" "}
          {plural(me.stats.review_count, "opinia", "opinie", "opinii")} · konto
          od {new Date(me.created_at).toLocaleDateString("pl-PL")}
        </p>
        {me.profile.bio && <p>{me.profile.bio}</p>}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Odznaki</CardTitle>
          <CardDescription>
            Przyznawane automatycznie za kolejne opinie.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          {me.badges.length === 0 ? (
            <span className="text-sm text-muted-foreground">
              Nie masz jeszcze odznak. Dodaj pierwszą opinię!
            </span>
          ) : (
            me.badges.map((b) => (
              <Badge key={b.id} variant="secondary" title={b.description}>
                {b.name}
              </Badge>
            ))
          )}
        </CardContent>
      </Card>

      <MyVenuesCard />

      <ProfileForm me={me} onSaved={load} />
    </div>
  )
}
