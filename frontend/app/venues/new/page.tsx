"use client"

import * as React from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { LocateFixedIcon } from "lucide-react"

import { api, type City, type Paginated } from "@/lib/api"
import { useAuth } from "@/hooks/use-auth"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button, buttonVariants } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Field,
  FieldDescription,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { GeocodeButton } from "@/components/geocode-button"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { Spinner } from "@/components/ui/spinner"

export default function NewVenuePage() {
  const router = useRouter()
  const { user } = useAuth()
  const [cities, setCities] = React.useState<City[]>([])
  const [lat, setLat] = React.useState("")
  const [lng, setLng] = React.useState("")
  const [locating, setLocating] = React.useState(false)
  const [saving, setSaving] = React.useState(false)
  const [error, setError] = React.useState<string | null>(null)

  React.useEffect(() => {
    api<Paginated<City>>("/cities?page_size=100").then((d) =>
      setCities(d.items)
    )
  }, [])

  function locate() {
    if (!navigator.geolocation) {
      setError("Twoja przeglądarka nie obsługuje lokalizacji.")
      return
    }
    setLocating(true)
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false)
        setLat(pos.coords.latitude.toFixed(6))
        setLng(pos.coords.longitude.toFixed(6))
      },
      () => {
        setLocating(false)
        setError("Nie udało się pobrać lokalizacji.")
      }
    )
  }

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    setSaving(true)
    setError(null)
    try {
      const venue = await api<{ id: number }>("/venues", {
        method: "POST",
        body: JSON.stringify({
          city_id: Number(form.get("city_id")),
          name: form.get("name"),
          address: form.get("address"),
          latitude: Number(lat),
          longitude: Number(lng),
        }),
      })
      router.push(`/venues/${venue.id}/edit`)
    } catch (err) {
      setError((err as Error).message)
      setSaving(false)
    }
  }

  if (!user) {
    return (
      <Alert>
        <AlertDescription>
          <Link href="/login" className="underline">
            Zaloguj się
          </Link>
          , aby dodać swój lokal.
        </AlertDescription>
      </Alert>
    )
  }

  return (
    <Card className="mx-auto w-full max-w-lg">
      <form onSubmit={submit} className="contents">
        <CardHeader>
          <CardTitle>Dodaj swój lokal</CardTitle>
          <CardDescription>
            Zostaniesz właścicielem lokalu i od razu ustawisz godziny otwarcia
            oraz menu.
          </CardDescription>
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
            <Field>
              <FieldLabel>Położenie</FieldLabel>
              <div className="grid grid-cols-2 gap-4">
                <Input
                  aria-label="Szerokość geograficzna"
                  placeholder="Szerokość, np. 50.6751"
                  type="number"
                  step="0.000001"
                  min={-90}
                  max={90}
                  required
                  value={lat}
                  onChange={(e) => setLat(e.target.value)}
                />
                <Input
                  aria-label="Długość geograficzna"
                  placeholder="Długość, np. 17.9213"
                  type="number"
                  step="0.000001"
                  min={-180}
                  max={180}
                  required
                  value={lng}
                  onChange={(e) => setLng(e.target.value)}
                />
              </div>
              <FieldDescription>
                Potrzebne do wyszukiwania lokali w pobliżu. Ustal je z adresu
                albo, jeśli jesteś w lokalu, użyj swojej lokalizacji.
              </FieldDescription>
              <div className="flex flex-wrap gap-2">
                <GeocodeButton
                  onFound={(r) => {
                    setError(null)
                    setLat(r.latitude)
                    setLng(r.longitude)
                  }}
                  onError={setError}
                />
                <Button
                  type="button"
                  variant="outline"
                  className="w-fit self-start"
                  onClick={locate}
                  disabled={locating}
                >
                  {locating ? (
                    <Spinner data-icon="inline-start" />
                  ) : (
                    <LocateFixedIcon data-icon="inline-start" />
                  )}
                  Użyj mojej lokalizacji
                </Button>
              </div>
            </Field>
            {error && (
              <Alert variant="destructive">
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}
          </FieldGroup>
        </CardContent>
        <CardFooter className="gap-2">
          <Button type="submit" disabled={saving}>
            {saving && <Spinner data-icon="inline-start" />}
            Dodaj lokal
          </Button>
          <Link
            href="/profile"
            className={buttonVariants({ variant: "ghost" })}
          >
            Anuluj
          </Link>
        </CardFooter>
      </form>
    </Card>
  )
}
