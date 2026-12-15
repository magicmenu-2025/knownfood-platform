import { test, expect } from "@playwright/test";
import { createHash } from "node:crypto";
import { stack2ArchiveHash, stack2Records } from "../src/lib/stack2";

test("the specifications section presents only the preserved Stack 2 library", async ({ page, request }) => {
  await page.goto("/specs");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Shared standards.Better food.");
  await expect(page.getByRole("status")).toHaveText(`${stack2Records.length} of ${stack2Records.length} specifications`);
  await expect(page.locator('a[href*="/specs/stack1"], a[href*="/specs/stack3"]')).toHaveCount(0);
  await expect(page.locator(".sp-result-list li")).toHaveCount(24);
  await page.getByRole("button", { name: /Show more specifications/ }).click();
  await expect(page.locator(".sp-result-list li")).toHaveCount(48);
  const xml = await (await request.get("/sitemaps/static.xml")).text();
  expect(xml).not.toMatch(/\/specs\/stack[13]/);
  expect(xml).toContain("/specs/stack2/kfs-3101");
  for (const url of ["/specs/stack1/kfs-3100", "/specs/stack3/review-23f51229/wp-2", "/specifications/stack1/KFS-3100.json", "/specifications/stack3/review-23f51229/compendium.json"]) {
    const res = await request.get(url, { maxRedirects: 0 });
    expect(res.status()).toBe(308);
    expect(res.headers().location).toBe("/specs");
  }
  const archive = await request.get("/specifications/stack2/definitions.zip");
  expect(createHash("sha256").update(await archive.body()).digest("hex")).toBe(stack2ArchiveHash);
});

test("search, family filters, views and sort survive a shareable URL", async ({ page }) => {
  await page.goto("/specs");
  await page.getByRole("button", { name: /KFS Food specifications/ }).click();
  await expect(page.getByRole("status")).toHaveText(`10 of ${stack2Records.length} specifications`);
  await page.getByLabel("Search specifications").fill("chicken");
  await expect(page.locator(".sp-result-list li")).toHaveCount(3);
  await page.getByRole("button", { name: "List view", exact: true }).click();
  await page.getByLabel("Sort by").selectOption("title");
  await page.reload();
  await expect(page.getByLabel("Search specifications")).toHaveValue("chicken");
  await expect(page.getByRole("button", { name: "List view", exact: true })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByLabel("Sort by")).toHaveValue("title");
  await expect(page.locator(".sp-result-list li")).toHaveCount(3);
  await page.getByRole("button", { name: "Clear filters" }).click();
  await page.getByLabel("Search specifications").fill("unfindablexyz");
  await expect(page.getByRole("heading", { name: "No specifications found" })).toBeVisible();
  await page.getByRole("button", { name: "Reset search" }).click();
  await expect(page.getByRole("status")).toHaveText(`${stack2Records.length} of ${stack2Records.length} specifications`);
});

test("full-text results include matching passages from inside documents", async ({ page }) => {
  await page.goto("/specs?q=censored");
  await expect(page.getByLabel("Search specifications")).toHaveValue("censored");
  await expect(page.locator('.sp-result-list a[href="/specs/stack2/ksp-0002"]')).toBeVisible();
  await expect(page.locator(".sp-result-list mark").first()).toHaveText(/censored/i);
});

test("configuration search preserves document, anchor, feedback and downloads on phones", async ({ page, request }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/specs/stack2");
  await expect(page).toHaveURL(/\/specs$/);
  await page.getByLabel("Search specifications").fill("KFS-3101-0001");
  await expect(page.getByRole("status")).toHaveText(`1 of ${stack2Records.length} specifications`);
  await page.locator(".sp-result-list li a").click();
  await expect(page).toHaveURL(/kfs-3101#KFS-3101-0001$/);
  await expect(page.locator("#KFS-3101-0001")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  const record = stack2Records.find((r) => r.id === "KFS-3101")!;
  const download = await request.get("/specifications/stack2/specs/KFS/KFS-3101.md");
  expect(createHash("sha256").update(await download.body()).digest("hex")).toBe(record.textHash);
  await page.getByRole("link", { name: "Comment on KFS-3101-0001", exact: true }).click();
  await page.getByLabel("Your comment").fill("Please clarify the sampling frequency.");
  await page.route("**/api/spec-feedback", async (route) => {
    expect(route.request().postDataJSON()).toMatchObject({ stack: 2, record: "KFS-3101", clause: "KFS-3101-0001" });
    await route.fulfill({ json: { receipt: "stack2-test" }, status: 201 });
  });
  await page.getByRole("button", { name: "Send comment" }).click();
  await expect(page.getByRole("status")).toContainText("stack2-test");
  await page.getByRole("link", { name: /Return to specifications/ }).click();
  await page.getByRole("link", { name: /Open resources/ }).click();
  await page.getByText("Invalid example · self-declared listing claiming IDENTICAL", { exact: true }).click();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("document contents and adjacent document navigation work", async ({ page }) => {
  await page.goto("/specs/stack2/ksp-0001");
  await page.getByRole("navigation", { name: "In this document", exact: true }).getByRole("link", { name: "03 Identifiers" }).click();
  await expect(page).toHaveURL(/#section-3$/);
  await expect(page.locator('.sp-desktop-toc a[href="#section-3"]')).toHaveAttribute("aria-current", "location");
  await page.getByRole("navigation", { name: "Adjacent specifications" }).getByRole("link", { name: /Next specification/ }).click();
  await expect(page).toHaveURL(/ksp-0002$/);
  await page.goto("/specs/stack2/kps-3230#R1");
  await expect(page.locator("td:target")).toHaveText("R1");
});

for (const [width, theme] of [[1280, "light"], [390, "dark"], [320, "light"]] as const) {
  test(`specification explorer and reader fit ${width}px in ${theme} mode`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.goto("/specs");
    await expect(page.getByRole("status")).toContainText(`${stack2Records.length} of ${stack2Records.length}`);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    expect(await page.locator(".sp-hero h1").evaluate((el) => getComputedStyle(el).fontFamily)).toContain("Archivo");
    await page.screenshot({ path: `test-results/specs-${width}-${theme}.png` });
    await page.getByLabel("Search specifications").fill("KFS-3101");
    await page.locator(".sp-result-list li a").click();
    await expect(page.locator("article")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    await page.screenshot({ path: `test-results/spec-reader-${width}-${theme}.png` });
  });
}
