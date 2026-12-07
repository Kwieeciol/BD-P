import { expect, test } from "@playwright/test"

import { newUser, openVenue, register } from "./helpers"

test("użytkownik dodaje opinię i dostaje odznakę, druga opinia jest odrzucana", async ({
  page,
}) => {
  await register(page, newUser())
  await openVenue(page, "Kraków", "Turecki Zakątek")

  await page.getByLabel("Sos").selectOption("5")
  await page.getByLabel("Mięso").selectOption("4")
  await page.getByLabel("Komentarz (opcjonalnie)").fill("Świetny sos, mięso trochę suche.")
  await page.getByRole("button", { name: "Wyślij opinię" }).click()

  await expect(page.getByText("Dziękujemy, Twoja opinia została dodana.")).toBeVisible()
  await expect(page.getByText("Nowa odznaka: Debiutant")).toBeVisible()
  await expect(page.getByRole("heading", { name: "Opinie (1)" })).toBeVisible()
  await expect(page.getByText("Świetny sos, mięso trochę suche.")).toBeVisible()

  await page.getByRole("button", { name: "Wyślij opinię" }).click()
  await expect(page.getByText("Masz już opinię o tym lokalu.")).toBeVisible()
  await expect(page.getByRole("heading", { name: "Opinie (1)" })).toBeVisible()
})

test("autor może usunąć swoją opinię", async ({ page }) => {
  await register(page, newUser())
  await openVenue(page, "Katowice", "Mariacka Grill")
  await page.getByLabel("Komentarz (opcjonalnie)").fill("Do usunięcia")
  await page.getByRole("button", { name: "Wyślij opinię" }).click()
  await expect(page.getByRole("heading", { name: "Opinie (1)" })).toBeVisible()

  page.once("dialog", (dialog) => dialog.accept())
  await page.getByRole("button", { name: "Usuń" }).click()

  await expect(page.getByRole("heading", { name: "Opinie (0)" })).toBeVisible()
  await expect(page.getByText("Do usunięcia")).toHaveCount(0)
})
