import { expect, test } from "@playwright/test"

import { OWNER, login, newUser, openVenue, register } from "./helpers"

test("właściciel zmienia godziny otwarcia i menu swojego lokalu", async ({ page }) => {
  await login(page, OWNER.email, OWNER.password)
  await page.getByRole("link", { name: "e2e_owner" }).click()
  await page.getByRole("link", { name: "Edytuj", exact: true }).click()
  await expect(page.getByRole("heading", { name: "Edycja lokalu" })).toBeVisible()

  await page.getByLabel("Niedziela – otwarte").check()
  await page.getByLabel("Niedziela – otwarcie").fill("12:00")
  await page.getByLabel("Niedziela – zamknięcie").fill("02:00")
  await page.getByRole("button", { name: "Zapisz godziny" }).click()
  await expect(page.getByText("Zapisano godziny otwarcia.")).toBeVisible()

  await page.getByLabel("Nowa pozycja").fill("Kebab testowy")
  await page.getByPlaceholder("Cena").fill("19.99")
  await page.getByRole("button", { name: "Dodaj" }).click()
  await expect(page.getByText("Zapisano menu.")).toBeVisible()

  await openVenue(page, "Opole", "Opolski Rożen")
  await expect(page.getByText("12:00–02:00")).toBeVisible()
  await expect(page.getByText("Kebab testowy")).toBeVisible()
  await expect(page.getByText("19.99 zł")).toBeVisible()
})

test("cena pozycji menu musi być większa od zera", async ({ page }) => {
  await login(page, OWNER.email, OWNER.password)
  await openVenue(page, "Opole", "Opolski Rożen")
  await page.getByRole("link", { name: "Edytuj godziny i menu" }).click()

  await page.getByLabel("Nowa pozycja").fill("Darmowy kebab")
  const price = page.getByPlaceholder("Cena")
  await price.fill("0")
  await page.getByRole("button", { name: "Dodaj" }).click()

  expect(await price.evaluate((el: HTMLInputElement) => el.validity.rangeUnderflow)).toBe(true)
  await expect(page.getByText("Zapisano menu.")).toHaveCount(0)
})

test("właściciel nie może edytować cudzego lokalu", async ({ page }) => {
  await login(page, OWNER.email, OWNER.password)
  await openVenue(page, "Opole", "Ozimska Grill")

  await expect(page.getByRole("link", { name: "Edytuj godziny i menu" })).toHaveCount(0)
  await page.goto(page.url() + "/edit")
  await expect(page.getByText("Możesz edytować tylko lokale przypisane do Ciebie.")).toBeVisible()
})

test("użytkownik dodaje własny lokal i zostaje jego właścicielem", async ({ page }) => {
  await register(page, newUser())
  await page.getByRole("link", { name: "Dodaj lokal" }).click()

  await page.getByLabel("Miasto").selectOption({ label: "Gdańsk" })
  await page.getByLabel("Nazwa").fill("Kebab nad Motławą")
  await page.getByLabel("Adres").fill("ul. Długa 1")
  await page.getByLabel("Szerokość geograficzna").fill("54.3490")
  await page.getByLabel("Długość geograficzna").fill("18.6520")
  await page.getByRole("button", { name: "Dodaj lokal" }).click()

  await expect(page.getByRole("heading", { name: "Edycja lokalu" })).toBeVisible()
  await openVenue(page, "Gdańsk", "Kebab nad Motławą")
  await expect(page.getByRole("link", { name: "Edytuj godziny i menu" })).toBeVisible()
})
