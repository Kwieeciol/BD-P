"use client"

import * as React from "react"
import Link from "next/link"

import { api, type City, type Paginated } from "@/lib/api"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { GeocodeButton } from "@/components/geocode-button"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"

type Message = { ok: boolean; text: React.ReactNode } | null

type OwnerLink = {
  id: number
  user: { id: number; display_name: string }
  venue: { id: number; name: string }
}

function Feedback({ message }: { message: Message }) {
  if (!message) return null
  return (
    <Alert variant={message.ok ? "default" : "destructive"}>
      <AlertDescription>{message.text}</AlertDescription>
    </Alert>
  )
}

function AddVenueCard() {
  const [cities, setCities] = React.useState<City[]>([])
  const [message, setMessage] = React.useState<Message>(null)

  React.useEffect(() => {
    api<Paginated<City>>("/cities?page_size=100").then((d) =>
      setCities(d.items)
    )
  }, [])

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const formEl = e.currentTarget
    const form = new FormData(formEl)
    try {
      const venue = await api<{ id: number; name: string }>("/admin/venues", {
        method: "POST",
        body: JSON.stringify({
          city_id: Number(form.get("city_id")),
          name: form.get("name"),
          address: form.get("address"),
          latitude: Number(form.get("latitude")),
          longitude: Number(form.get("longitude")),
        }),
      })
      formEl.reset()
      setMessage({
        ok: true,
        text: (
          <>
            Dodano lokal{" "}
            <Link href={`/venues/${venue.id}`} className="underline">
              {venue.name}
            </Link>{" "}
            (ID {venue.id}).
          </>
        ),
      })
    } catch (err) {
      setMessage({ ok: false, text: (err as Error).message })
    }
  }

  return (
    <Card>
      <form onSubmit={submit} className="contents">
        <CardHeader>
          <CardTitle>Dodaj lokal</CardTitle>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field>
              <FieldLabel htmlFor="city_id">Miasto</FieldLabel>
              <NativeSelect id="city_id" name="city_id" required>
                {cities.map((c) => (
                  <NativeSelectOption key={c.id} value={c.id}>
                    {c.name}
                  </NativeSelectOption>
                ))}
              </NativeSelect>
            </Field>
            <Field>
              <FieldLabel htmlFor="name">Nazwa</FieldLabel>
              <Input
                id="name"
                name="name"
                required
                minLength={2}
                maxLength={150}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="address">Adres</FieldLabel>
              <Input
                id="address"
                name="address"
                required
                minLength={3}
                maxLength={255}
              />
            </Field>
            <div className="grid grid-cols-2 gap-4">
              <Field>
                <FieldLabel htmlFor="latitude">Szerokość geogr.</FieldLabel>
                <Input
                  id="latitude"
                  name="latitude"
                  type="number"
                  step="0.000001"
                  min={-90}
                  max={90}
                  required
                />
              </Field>
              <Field>
                <FieldLabel htmlFor="longitude">Długość geogr.</FieldLabel>
                <Input
                  id="longitude"
                  name="longitude"
                  type="number"
                  step="0.000001"
                  min={-180}
                  max={180}
                  required
                />
              </Field>
            </div>
            <GeocodeButton
              onFound={(r, form) => {
                setMessage(null)
                ;(
                  form.elements.namedItem("latitude") as HTMLInputElement
                ).value = r.latitude
                ;(
                  form.elements.namedItem("longitude") as HTMLInputElement
                ).value = r.longitude
              }}
              onError={(text) => setMessage({ ok: false, text })}
            />
            <Feedback message={message} />
          </FieldGroup>
        </CardContent>
        <CardFooter>
          <Button type="submit">Dodaj lokal</Button>
        </CardFooter>
      </form>
    </Card>
  )
}

function OwnersCard() {
  const [links, setLinks] = React.useState<OwnerLink[]>([])
  const [message, setMessage] = React.useState<Message>(null)

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const formEl = e.currentTarget
    const form = new FormData(formEl)
    try {
      const link = await api<OwnerLink>("/admin/venue-owners", {
        method: "POST",
        body: JSON.stringify({
          user_id: Number(form.get("user_id")),
          venue_id: Number(form.get("venue_id")),
        }),
      })
      setLinks((prev) => [link, ...prev])
      formEl.reset()
      setMessage({
        ok: true,
        text: `${link.user.display_name} jest teraz właścicielem lokalu ${link.venue.name}.`,
      })
    } catch (err) {
      setMessage({ ok: false, text: (err as Error).message })
    }
  }

  async function remove(link: OwnerLink) {
    try {
      await api(`/admin/venue-owners/${link.id}`, { method: "DELETE" })
      setLinks((prev) => prev.filter((l) => l.id !== link.id))
      setMessage({ ok: true, text: "Usunięto przypisanie właściciela." })
    } catch (err) {
      setMessage({ ok: false, text: (err as Error).message })
    }
  }

  return (
    <Card>
      <form onSubmit={submit} className="contents">
        <CardHeader>
          <CardTitle>Przypisz właściciela</CardTitle>
          <CardDescription>
            ID użytkownika znajdziesz w zakładce Użytkownicy, ID lokalu w
            adresie jego strony.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <div className="grid grid-cols-2 gap-4">
              <Field>
                <FieldLabel htmlFor="user_id">ID użytkownika</FieldLabel>
                <Input
                  id="user_id"
                  name="user_id"
                  type="number"
                  min={1}
                  required
                />
              </Field>
              <Field>
                <FieldLabel htmlFor="venue_id">ID lokalu</FieldLabel>
                <Input
                  id="venue_id"
                  name="venue_id"
                  type="number"
                  min={1}
                  required
                />
              </Field>
            </div>
            <Feedback message={message} />
            {links.length > 0 && (
              <div className="flex flex-col gap-2 text-sm">
                <span className="text-muted-foreground">
                  Przypisane w tej sesji:
                </span>
                {links.map((l) => (
                  <div
                    key={l.id}
                    className="flex items-center justify-between gap-2"
                  >
                    <span>
                      {l.user.display_name} → {l.venue.name}
                    </span>
                    <Button
                      size="xs"
                      variant="destructive"
                      onClick={() => remove(l)}
                    >
                      Usuń
                    </Button>
                  </div>
                ))}
              </div>
            )}
          </FieldGroup>
        </CardContent>
        <CardFooter>
          <Button type="submit">Przypisz</Button>
        </CardFooter>
      </form>
    </Card>
  )
}

function VenueStatusCard() {
  const [message, setMessage] = React.useState<Message>(null)

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const formEl = e.currentTarget
    const isActive =
      (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") ===
      "activate"
    const id = Number(new FormData(formEl).get("status_venue_id"))
    try {
      const venue = await api<{ id: number; name: string }>(
        `/admin/venues/${id}`,
        { method: "PATCH", body: JSON.stringify({ is_active: isActive }) }
      )
      formEl.reset()
      setMessage({
        ok: true,
        text: isActive ? (
          <>
            Przywrócono lokal{" "}
            <Link href={`/venues/${venue.id}`} className="underline">
              {venue.name}
            </Link>
            .
          </>
        ) : (
          `Dezaktywowano lokal ${venue.name} (ID ${venue.id}).`
        ),
      })
    } catch (err) {
      setMessage({ ok: false, text: (err as Error).message })
    }
  }

  return (
    <Card>
      <form onSubmit={submit} className="contents">
        <CardHeader>
          <CardTitle>Dezaktywuj lokal</CardTitle>
          <CardDescription>
            Lokal znika z wyszukiwarki, rankingów i swojej strony. Opinie
            zostają, więc można go później przywrócić.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field>
              <FieldLabel htmlFor="status_venue_id">ID lokalu</FieldLabel>
              <Input
                id="status_venue_id"
                name="status_venue_id"
                type="number"
                min={1}
                required
              />
            </Field>
            <Feedback message={message} />
          </FieldGroup>
        </CardContent>
        <CardFooter className="gap-2">
          <Button type="submit" value="deactivate" variant="destructive">
            Dezaktywuj
          </Button>
          <Button type="submit" value="activate" variant="outline">
            Przywróć
          </Button>
        </CardFooter>
      </form>
    </Card>
  )
}

export function VenuesTab() {
  return (
    <div className="grid items-start gap-4 md:grid-cols-2">
      <AddVenueCard />
      <div className="grid gap-4">
        <OwnersCard />
        <VenueStatusCard />
      </div>
    </div>
  )
}
