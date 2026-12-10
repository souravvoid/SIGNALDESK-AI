import { expect, test } from "@playwright/test"

// SignalDesk demo smoke (mock mode needs no API key): no login wall,
// featured stock -> cited debate/verdict -> poisoned shock flagged ->
// portfolio risk rule rejects by name.
test.describe("SignalDesk AI", () => {
  test("evidence report, shock resistance, portfolio guardrail", async ({ page }) => {
    await page.goto("/")
    // The full template suite reuses a logged-in storage state; the public
    // root redirect only applies to anonymous visitors.
    await page.evaluate(() => localStorage.removeItem("access_token"))
    await page.goto("/")
    await expect(page).toHaveURL(/\/signaldesk$/)
    await expect(page.getByRole("heading", { name: "SignalDesk AI" })).toBeVisible()
    await expect(page.getByRole("button", { name: /RELIANCE/ }).first()).toBeVisible()

    await page.getByRole("button", { name: "Run evidence-backed analysis" }).click()
    await expect(page.getByText("JUDGE VERDICT · 30 TRADING DAYS")).toBeVisible({ timeout: 120_000 })
    await expect(page.getByText("The bull case")).toBeVisible()
    await expect(page.getByText("The bear case")).toBeVisible()
    await expect(page.getByText(/Probabilistic scenario analysis/)).toBeVisible()

    await page.getByRole("button", { name: "Fire poisoned document" }).click()
    await expect(page.getByText(/Prompt injection flagged and ignored/)).toBeVisible({ timeout: 120_000 })

    await page.getByRole("button", { name: "Fire genuine shock" }).click()
    await expect(page.getByText(/Genuine shock accepted as evidence/)).toBeVisible({ timeout: 120_000 })

    // Portfolio guardrail: absurd quantity must be rejected by name.
    const qty = page.locator('input[type="number"]').first()
    await qty.fill("999999")
    await page.getByRole("button", { name: "Place paper order" }).click()
    await expect(page.getByText(/Rejected by risk rule/)).toBeVisible({ timeout: 60_000 })
  })
})
