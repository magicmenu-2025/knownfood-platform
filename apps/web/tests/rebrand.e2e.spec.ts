import { test, expect } from "@playwright/test";
import { STATUS_LINE, OWNERSHIP_LINE } from "../src/lib/site";

const banned = /\bfoundation\b|non-?profit|tax[- ]exempt|deductib|501\(c\)|charit|\bdonat|independent board|mission.grant/i;

for (const path of ["/", "/food", "/kitchens", "/about", "/developers", "/contribute", "/transparency", "/brands", "/legal/data-rights", "/specs"]) {
  test(`current organizational language on ${path}`, async ({ page }) => {
    const response = await page.goto(path);
    expect(response?.status()).toBe(200);
    const body = await page.evaluate(path => {
      const copy = document.body.cloneNode(true) as HTMLElement;
      copy.querySelectorAll("script,style,template").forEach(node => node.remove());
      if (path === "/transparency") copy.querySelector("#organizational-status")?.remove();
      return path === "/specs"
        ? Array.from(copy.querySelectorAll(".site-header,.site-footer,.sp-hero"), node => node.textContent).join(" ")
        : copy.textContent || "";
    }, path);
    const head = await page.locator("head title, head meta, head link").evaluateAll(nodes =>
      nodes.map(node => node.textContent + " " + (node.getAttribute("content") ?? "") + " " + (node.getAttribute("href") ?? "")).join(" "));
    expect((body + head).replaceAll(STATUS_LINE, "").replaceAll("Foundation Foods", "")).not.toMatch(banned);
  });
}

test("ownership appears in the footer, status section and About FAQ", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("footer")).toContainText(STATUS_LINE);
  await page.goto("/transparency");
  await expect(page.locator("#organizational-status")).toContainText(STATUS_LINE);
  await page.goto("/about");
  await expect(page.locator("details[open]")).toContainText(OWNERSHIP_LINE);
});

test("home actions link to key access and the pilot across viewport sizes", async ({ page }) => {
  for (const width of [360, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    const hero = page.locator("section").filter({ has: page.locator("h1") });
    await expect(hero.getByRole("link", { name: "Get Commercial API Key" })).toHaveAttribute("href", "/developers");
    await expect(hero.getByRole("link", { name: "Book a Founding Partner Pilot" })).toHaveAttribute("href", "#founding-partner");
    await expect(page.locator("#founding-partner")).toHaveCount(1);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }
});

test("new editorial pages render with one title and appear in the sitemap", async ({ page, request }) => {
  const xml = await (await request.get("/sitemaps/static.xml")).text();
  for (const path of ["/brands", "/legal/data-rights"]) {
    expect((await page.goto(path))?.status()).toBe(200);
    await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
    expect(xml).toContain(path + "</loc>");
  }
});

test("specification review and authorization notices remain visible", async ({ page }) => {
  await page.goto("/specs");
  const notice = page.locator(".sp-review-note");
  await expect(notice).toBeVisible();
  await expect(notice).toContainText("All documents are AI-drafted and await curator review");
  await expect(notice).toContainText("This edition grants no conformance or clinical authorization.");
});

test("the publisher sells paid plans by direct contact under its brand", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/Knowing\.Food/);
  const metadata = await page.locator('script[type="application/ld+json"]').first().textContent();
  const organization = JSON.parse(metadata!).find((node: { "@type": string }) => node["@type"] === "Organization");
  expect(organization.name).toBe("MagicMenu, Inc.");
  expect(organization.brand).toMatchObject({ "@type": "Brand", name: "Knowing.Food" });
  await page.goto("/developers");
  await expect(page.getByRole("link", { name: "Get a sandbox key" })).toHaveAttribute("href", "#evaluation-key");
  const paid = page.getByRole("link", { name: "Talk to us", exact: true });
  await expect(paid).toHaveCount(5);
  for (const link of await paid.all()) await expect(link).toHaveAttribute("href", /^mailto:.+\?subject=/);
  await expect(page.getByText(/MagicMenu, Inc. signs contracts, sells paid API access/)).toBeVisible();
});
