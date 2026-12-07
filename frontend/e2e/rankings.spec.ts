import { expect, test } from "@playwright/test"

import { openVenue } from "./helpers"

test("gość wybiera miasto i widzi ranking posortowany po Kebab Index", async ({ page }) => {
  await page.goto("/")
  await page.getByLabel("Szukaj miasta").fill("opo")
  await page.getByRole("link", { name: "Opole" }).click()

  await expect(page.getByRole("heading", { name: "Opole" })).toBeVisible()
  const rows = page.getByRole("row")
  await expect(rows.nth(1)).toContainText("Piastowski Döner")
  await expect(rows.nth(1)).toContainText("92")
  await expect(rows.last()).toContainText("Całodobowy Kebab")
  await expect(rows.last()).toContainText("Za mało ocen")
})

test("ranking w wybranej kategorii", async ({ page }) => {
  await page.goto("/")
  await page.getByRole("link", { name: "Opole" }).click()

  await page.getByLabel("Ranking").selectOption({ label: "Sos" })

  await expect(page.getByRole("columnheader", { name: "Sos (0–100)" })).toBeVisible()
  await expect(page.getByRole("row")).toHaveCount(6)
})

test("lokale z mniej niż 5 opiniami są oznaczone jako za mało ocen", async ({ page }) => {
  await page.goto("/")
  await page.getByRole("link", { name: "Kraków" }).click()

  await expect(page.getByText("Za mało ocen")).toHaveCount(3)
})

test("szczegóły lokalu: oceny, godziny, menu i opinie", async ({ page }) => {
  await openVenue(page, "Opole", "Ozimska Grill")

  await expect(page.getByText("Godziny otwarcia")).toBeVisible()
  await expect(page.getByText("Menu", { exact: true })).toBeVisible()
  await expect(page.getByRole("heading", { name: "Opinie (6)" })).toBeVisible()
  await expect(page.getByText("aby dodać opinię")).toBeVisible()
})

test("lokal bez opinii informuje o braku ocen", async ({ page }) => {
  await openVenue(page, "Kraków", "Kazimierz Kebab")

  await expect(page.getByText("Brak opinii")).toBeVisible()
})
