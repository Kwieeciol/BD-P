import { expect, test } from "@playwright/test"

test.use({ permissions: ["geolocation"] })

test.describe("w pobliżu Rynku w Opolu", () => {
  test.use({ geolocation: { latitude: 50.67, longitude: 17.93 } })

  test("pokazuje otwarte lokale z odległością", async ({ page }) => {
    await page.goto("/nearby")
    await page.getByRole("button", { name: "Użyj mojej lokalizacji" }).click()

    const venue = page.getByRole("link").filter({ hasText: "Całodobowy Kebab" })
    await expect(venue).toContainText("0 m")
    await expect(venue).toContainText("otwarte do 05:59")
  })

  test("sortowanie po nazwie", async ({ page }) => {
    await page.goto("/nearby")
    await page.getByRole("button", { name: "Użyj mojej lokalizacji" }).click()
    await page.getByLabel("Promień").selectOption("5")
    await page.getByLabel("Sortuj").selectOption("name")

    const names = await page.locator('[data-slot="card-title"]').allTextContents()
    expect(names.length).toBeGreaterThan(0)
    expect(names).toEqual([...names].sort((a, b) => a.localeCompare(b, "pl")))
  })
})

test.describe("z dala od lokali", () => {
  test.use({ geolocation: { latitude: 53.5, longitude: 15.5 } })

  test("brak wyników proponuje większy promień", async ({ page }) => {
    await page.goto("/nearby")
    await page.getByRole("button", { name: "Użyj mojej lokalizacji" }).click()

    await expect(page.getByText("Brak otwartych lokali w promieniu 2 km")).toBeVisible()
    await page.getByRole("button", { name: "Szukaj w promieniu 5 km" }).click()
    await expect(page.getByText("Brak otwartych lokali w promieniu 5 km")).toBeVisible()
  })
})
