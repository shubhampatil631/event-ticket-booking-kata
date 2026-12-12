import { expect, test } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const SCREENSHOTS_DIR = fileURLToPath(new URL("../../docs/screenshots", import.meta.url));

test.describe.configure({ mode: "serial" });

test("admin journey: create event and add seats", async ({ page }) => {
  const adminEmail = process.env.E2E_ADMIN_EMAIL ?? "admin@example.com";
  const adminPassword = process.env.E2E_ADMIN_PASSWORD ?? "admin12345";

  await page.goto("/login");
  await page.getByLabel("Email").fill(adminEmail);
  await page.getByLabel("Password").fill(adminPassword);
  await page.getByRole("button", { name: /sign in/i }).click();

  await page.getByRole("link", { name: /^admin$/i }).click();
  await expect(page).toHaveURL(/\/admin/);

  const code = `E2E-${Date.now().toString().slice(-6)}`;
  await page.getByRole("button", { name: /create event/i }).click();
  await page.getByLabel(/event code/i).fill(code);
  await page.getByLabel(/^name$/i).fill("Playwright Live");
  await page.getByLabel(/venue/i).fill("Pune Dome");
  await page.getByLabel(/date & time/i).fill("2027-06-15T19:00");
  await page.getByLabel(/ticket price/i).fill("750");
  await page.getByLabel(/seats available/i).fill("40");
  await page.getByRole("button", { name: /save event/i }).click();

  await expect(page.getByText(code)).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "06-admin-panel.png"), fullPage: true });

  const row = page.locator("tr", { hasText: code });
  await row.getByRole("button", { name: /add seats/i }).click();
  await page.getByLabel(/seats to add/i).fill("10");
  await page.getByRole("dialog").getByRole("button", { name: /^add seats$/i }).click();
  await expect(row.getByText("50")).toBeVisible();
});

test("user journey: register, login, search, book 2 tickets, cancel in My Bookings", async ({
  page,
}) => {
  const uniqueEmail = `e2e-${Date.now()}@example.com`;

  await page.goto("/register");
  await page.getByLabel("Full name").fill("E2E User");
  await page.getByLabel("Email").fill(uniqueEmail);
  await page.getByLabel("Password").fill("password123");
  await page.getByRole("button", { name: /create account/i }).click();

  await expect(page).toHaveURL(/\/login/);
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "01-login.png"), fullPage: true });

  await page.getByLabel("Email").fill(uniqueEmail);
  await page.getByLabel("Password").fill("password123");
  await page.getByRole("button", { name: /sign in/i }).click();

  await expect(page).toHaveURL(/\/$/);
  await page.waitForLoadState("networkidle");
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "02-events-list.png"), fullPage: true });

  await page.getByLabel(/search name/i).fill("Playwright");
  await page.waitForTimeout(450);
  await page.screenshot({
    path: path.join(SCREENSHOTS_DIR, "03-search-results.png"),
    fullPage: true,
  });
  await page.getByRole("button", { name: /reset filters/i }).click();
  await page.waitForTimeout(450);

  await page.setViewportSize({ width: 375, height: 812 });
  await page.screenshot({
    path: path.join(SCREENSHOTS_DIR, "07-mobile-375px.png"),
    fullPage: true,
  });
  await page.setViewportSize({ width: 1280, height: 800 });

  await page.getByRole("button", { name: /book tickets/i }).first().click();
  await page.getByRole("button", { name: /increase ticket count/i }).click();
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "04-booking-modal.png") });
  await page.getByRole("button", { name: /confirm booking/i }).click();

  await page.getByRole("link", { name: /my bookings/i }).click();
  await expect(page).toHaveURL(/\/bookings/);
  await page.waitForLoadState("networkidle");
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "05-my-bookings.png"), fullPage: true });

  await page.getByRole("button", { name: /cancel booking/i }).first().click();
  await page.getByRole("button", { name: /confirm cancel/i }).click();
  await expect(page.getByText(/cancelled/i).first()).toBeVisible();
});
