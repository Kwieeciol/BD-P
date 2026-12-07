"use client"

import * as React from "react"
import { MapPinIcon } from "lucide-react"

import { api } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"

export type GeocodeResult = {
  latitude: string
  longitude: string
  display_name: string
}

export function GeocodeButton({
  onFound,
  onError,
}: {
  onFound: (result: GeocodeResult, form: HTMLFormElement) => void
  onError: (message: string) => void
}) {
  const [loading, setLoading] = React.useState(false)

  async function lookup(e: React.MouseEvent<HTMLButtonElement>) {
    const form = e.currentTarget.form
    if (!form) return
    const address = form.elements.namedItem("address") as HTMLInputElement
    const city = form.elements.namedItem("city_id") as HTMLSelectElement
    if (!address.reportValidity() || !city.reportValidity()) return

    setLoading(true)
    try {
      const params = new URLSearchParams({
        address: address.value,
        city_id: city.value,
      })
      onFound(await api<GeocodeResult>(`/geocode?${params}`), form)
    } catch (err) {
      onError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Button
      type="button"
      variant="outline"
      className="w-fit self-start"
      onClick={lookup}
      disabled={loading}
    >
      {loading ? (
        <Spinner data-icon="inline-start" />
      ) : (
        <MapPinIcon data-icon="inline-start" />
      )}
      Ustal z adresu
    </Button>
  )
}
