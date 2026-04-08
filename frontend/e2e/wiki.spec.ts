import { test, expect } from "@playwright/test";

test.describe("DeepWiki", () => {
  test("home page renders repo input", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("h1")).toContainText("DeepWiki");
    await expect(page.locator('input[placeholder*="github.com"]')).toBeVisible();
  });

  test("home page has generate button", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator('button[type="submit"]')).toBeVisible();
    await expect(page.locator('button[type="submit"]')).toContainText("Generate Wiki");
  });

  test("empty submission does not navigate", async ({ page }) => {
    await page.goto("/");
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL("/");
  });
});
