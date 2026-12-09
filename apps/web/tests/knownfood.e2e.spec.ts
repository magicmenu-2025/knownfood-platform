/**
 * Regression coverage for the original KnownFood product flows in the foundation.
 * Uses only scripts/knownfood-test-api.mjs: synthetic product UUID
 * f0000000-0000-4000-8000-000000000001, slug fixture-pantry-oat-blend.
 * Start the Next server with KNOWNFOOD_API_URL=http://127.0.0.1:4020.
 */
import { test, expect, type APIRequestContext } from "@playwright/test";

const fixture = "knowingfood-browser-fixture-v1";
const slug = "fixture-pantry-oat-blend";
const productName = "Fixture Pantry Oat Blend";
const fakeKey = "kf_test_only_not_a_real_credential";
const gtin = "00000000000017";

async function requireSyntheticApi(request: APIRequestContext) {
  const response = await request.get("/api/catalog/search?q=__knownfood_fixture__");
  expect(response.status(), "The local synthetic KnownFood API must be running").toBe(200);
  expect((await response.json()).fixture, "Refusing to test key issuance or batch resolution against a non-fixture API").toBe(fixture);
}

test.beforeEach(async ({ request }) => {
  await requireSyntheticApi(request);
});

test("food search preserves all six domains, channels and submitted query", async ({ page }) => {
  const cases = [
    ["food", productName],
    ["beverage", "Fixture Sparkling Water"],
    ["supplement", "Fixture Nutrition Supplement"],
    ["non_food_disposable", "Fixture Paper Plate"],
    ["non_food_chemical", "Fixture Kitchen Detergent"],
    ["non_food_equipment", "Fixture Serving Ladle"],
  ];
  await page.goto("/search");
  const domain = page.getByLabel("Item domain");
  await expect(domain.locator("option")).toHaveCount(7);
  for (const [index, [value, name]] of cases.entries()) {
    const channel = index % 2 ? "foodservice" : "retail";
    await page.getByLabel("Search terms").fill("Fixture");
    await page.getByLabel("Channel").selectOption(channel);
    await domain.selectOption(value);
    await page.getByRole("button", { name: "Apply filters", exact: true }).click();
    await expect(page).toHaveURL(new RegExp(`item_domain=${value}(?:&|$)`));
    await expect(page.getByLabel("Channel")).toHaveValue(channel);
    await expect(page.getByLabel("Search terms")).toHaveValue("Fixture");
    await expect(page.locator(".cards.results .card")).toHaveCount(1);
    await expect(page.getByRole("heading", { name, exact: true })).toBeVisible();
  }
});

test("strict exclusions remain distinct from the explicit Include NII control", async ({ page }) => {
  await page.goto("/search?q=Fixture&item_domain=food");
  await expect(page.getByRole("checkbox", { name: "Include NII" })).not.toBeChecked();
  await page.getByRole("checkbox", { name: "soybeans", exact: true }).check();
  await page.getByRole("button", { name: "Apply filters", exact: true }).click();
  await expect(page.getByText("No matching products. Adjust the query or filters.")).toBeVisible();
  await page.getByRole("checkbox", { name: "Include NII" }).check();
  await page.getByRole("button", { name: "Apply filters", exact: true }).click();
  await expect(page).toHaveURL(/allow_nii=true/);
  await expect(page.getByText("NII records are included in allergen exclusions.")).toBeVisible();
  await expect(page.getByRole("heading", { name: productName, exact: true })).toBeVisible();
  await expect(page.getByText(/Cross-contact remains unverified/)).toBeVisible();
});

test("product HTML, evidence and history preserve qualified allergen claims and unknown nutrition", async ({ page, request }) => {
  const response = await request.get(`/product/${slug}`);
  expect(response.status()).toBe(200);
  const html = await response.text();
  expect(html).toContain(productName);
  expect(html).toContain("application/ld+json");
  expect(html).toContain(gtin);
  expect(html).toContain("Ingredient composition");
  await page.goto(`/product/${slug}`);
  await expect(page.getByRole("heading", { name: productName, exact: true })).toBeVisible();
  const milk = page.locator(".matrix > div").filter({ has: page.getByText("milk", { exact: true }) });
  const sesame = page.locator(".matrix > div").filter({ has: page.getByText("sesame", { exact: true }) });
  const fish = page.locator(".matrix > div").filter({ has: page.getByText("fish", { exact: true }) });
  await expect(milk).toContainText("Verified free-from");
  await expect(milk).toContainText("rd reviewed");
  await expect(sesame).toContainText("Unknown");
  await expect(sesame).not.toContainText("Verified free-from");
  await expect(fish).toContainText("Unknown");
  const nutrition = page.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Nutrition Facts", exact: true }) });
  await expect(nutrition.locator(".fact")).toContainText("0 kcal");
  const fdcUrl = "https://fdc.nal.usda.gov/portal-data/external/900002";
  await expect(nutrition.getByRole("link", { name: /USDA FoodData Central · 900002/ })).toHaveAttribute("href", fdcUrl);
  await nutrition.locator(".fact summary").click();
  await expect(nutrition.locator(".fact").getByRole("link")).toHaveAttribute("href", fdcUrl);
  await expect(page.getByRole("link", { name: /FDC 900001/ })).toHaveAttribute("href", "https://fdc.nal.usda.gov/portal-data/external/900001");
  await expect(nutrition.locator(".clinical > div").filter({ has: page.getByText("sodium", { exact: true }) })).toContainText("0 mg");
  await expect(nutrition.locator(".clinical > div").filter({ has: page.getByText("potassium", { exact: true }) })).toContainText("Unreported");
  await expect(page.getByRole("link", { name: /synthetic fixture label v2/ })).toBeVisible();
  await page.getByRole("button", { name: "Per 100 g", exact: true }).click();
  await expect(nutrition.locator(".fact")).toContainText("240 kcal");
  await page.getByRole("button", { name: "Per serving", exact: true }).click();
  await page.getByLabel("Formulation").selectOption("f1000000-0000-4000-8000-000000000001");
  await expect(milk).toContainText("Contains");
  await expect(milk).not.toContainText("Verified free-from");
  await expect(nutrition.locator(".fact")).toContainText("80 kcal");
  await expect(page.getByRole("link", { name: /synthetic fixture label v1/ })).toBeVisible();
  await expect(page.getByRole("link", { name: /synthetic fixture label v2/ })).toHaveCount(0);
});

test("recall mode shows a pending recall number with its event reference", async ({ page }) => {
  await page.goto("/search?view=recalls");
  await expect(page.getByRole("heading", { name: "Active allergen recalls", exact: true })).toBeVisible();
  await expect(page.getByText("Synthetic fixture recall: undeclared wheat. Not a real recall.")).toBeVisible();
  await expect(page.getByRole("link", { name: "FDA event 900000 · Recall number pending" })).toHaveAttribute("href", /event_id/);
});

for (const [path, ids] of [
  ["/food", ["index", "states", "recalls", "sheet", "rights", "api"]],
  ["/recipes", ["catalog", "protocols", "trust", "sources", "api"]],
  ["/kitchens", ["twin", "run", "proof", "receiving", "shared", "api"]],
] as const) {
  test(`${path} navigation links lead to existing sections on the same page`, async ({ page }) => {
    await page.goto(path);
    const links = page.getByRole("navigation", { name: "On this page" }).getByRole("link");
    await expect(links).toHaveCount(ids.length);
    for (const [index, id] of ids.entries()) {
      await expect(links.nth(index)).toHaveAttribute("href", `#${id}`);
      await expect(page.locator(`#${id}`)).toHaveCount(1);
    }
    await links.last().click();
    await expect(page).toHaveURL(`${path}#api`);
  });
}

test("old library URLs redirect to the relevant public content", async ({ page, request }) => {
  const redirects = {
    "/index": "/food#index",
    "/states": "/food#states",
    "/recalls": "/search?view=recalls",
    "/sheet": "/food#sheet",
    "/rights": "/food#rights",
    "/catalog": "/recipes#catalog",
    "/protocols": "/recipes#protocols",
    "/trust": "/recipes#trust",
    "/sources": "/recipes#sources",
    "/twin": "/kitchens#twin",
    "/run": "/kitchens#run",
    "/proof": "/kitchens#proof",
    "/receiving": "/kitchens#receiving",
    "/shared": "/kitchens#shared",
    "/api": "/developers",
  };
  await Promise.all(Object.entries(redirects).map(async ([source, target]) => {
    const response = await request.get(source, { maxRedirects: 0 });
    expect(response.status(), source).toBe(308);
    expect(response.headers().location, source).toBe(target);
  }));
  expect((await page.goto("/recalls"))?.status()).toBe(200);
  await expect(page).toHaveURL("/search?view=recalls");
  await expect(page.getByRole("heading", { level: 1, name: "Active allergen recalls" })).toBeVisible();
  expect((await request.get("/api/health")).status()).toBe(200);
});

test("the original Community key and batch console use only the synthetic API", async ({ page, request }) => {
  // This check goes through the very relay used by the write controls, before clicking either.
  await requireSyntheticApi(request);
  await page.goto("/developers");
  const access = page.locator("#food-access");
  await access.getByRole("button", { name: "Generate free key", exact: true }).click();
  await expect(access.locator("code.key")).toHaveText(fakeKey);
  const console = access.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Food API console", exact: true }) });
  await console.getByLabel("Endpoint", { exact: true }).selectOption("batch");
  await expect(console.getByLabel("API key", { exact: true })).toHaveValue(fakeKey);
  // The accessible name excludes the textarea's initial JSON inside its label.
  await console.getByRole("textbox", { name: "Request JSON", exact: true }).fill(JSON.stringify({ items: [{ gtin }, { gtin: "00000000000000" }, { gtin }] }));
  await console.getByRole("button", { name: "Run request", exact: true }).click();
  const output = console.locator("pre[aria-live=polite]");
  await expect(output).toContainText("200 OK");
  const payload = JSON.parse((await output.innerText()).split("\n").slice(1).join("\n"));
  expect(payload.results.map((row: { line_index: number }) => row.line_index)).toEqual([0, 1, 2]);
  expect(payload.results[0].matches[0].pds.slug).toBe(slug);
  expect(payload.results[1].matches).toEqual([]);
  expect(payload.results[2].matches[0].product_id).toBe(payload.results[0].matches[0].product_id);
  expect(payload.results[0].matches[0].pds.identifiers[0].identifier_value).toBe(gtin);
  await console.getByLabel("Endpoint", { exact: true }).selectOption("usage");
  await console.getByRole("button", { name: "Run request", exact: true }).click();
  await expect(output).toContainText('"monthly_quota": 500');
  await access.getByRole("button", { name: "Hide key", exact: true }).click();
  await expect(access.locator("code.key")).toHaveCount(0);
  await expect(console.getByLabel("API key", { exact: true })).toHaveValue("");
});

test("the sitemap index retains multiple product shards and original product paths", async ({ request }) => {
  const index = await request.get("/sitemap.xml");
  expect(index.status()).toBe(200);
  expect(index.headers()["content-type"]).toContain("application/xml");
  const text = await index.text();
  const locations = [...text.matchAll(/<loc>([^<]+)<\/loc>/g)].map((match) => new URL(match[1]));
  expect(locations.map((url) => url.pathname)).toEqual(["/sitemaps/static.xml", "/sitemaps/products-0.xml", "/sitemaps/products-1.xml"]);
  expect(new Set(locations.map((url) => url.origin)).size).toBe(1);
  const productPaths: string[] = [];
  for (const shard of [0, 1]) {
    const response = await request.get(`/sitemaps/products-${shard}.xml`);
    expect(response.status()).toBe(200);
    const xml = await response.text();
    productPaths.push(...[...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((match) => new URL(match[1]).pathname));
    expect(xml.match(/<lastmod>2026-11-01T12:00:00Z<\/lastmod>/g)).toHaveLength(3);
  }
  expect(new Set(productPaths).size).toBe(6);
  expect(productPaths).toContain(`/product/${slug}`);
  expect((await request.get("/sitemaps/products-2.xml")).status()).toBe(404);
  expect((await request.get("/sitemaps/products-01.xml")).status()).toBe(404);
});

for (const viewport of [{ width: 1440, height: 1000 }, { width: 360, height: 780 }]) {
  test(`foundation homepage fits ${viewport.width}px and saves a review image`, async ({ page }, testInfo) => {
    await page.setViewportSize(viewport);
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(viewport.width);
    const path = testInfo.outputPath(`knowingfood-home-${viewport.width}.png`);
    await page.screenshot({ path, fullPage: true, animations: "disabled" });
    await testInfo.attach(`Foundation homepage — ${viewport.width}px`, { path, contentType: "image/png" });
  });
}

test("food landing reports live index counts and links recall evidence", async ({ page, request }) => {
  const stats = await (await request.get("http://127.0.0.1:4020/v1/stats")).json();
  await page.goto("/food");
  const facts = page.locator("main dl");
  await expect(facts.locator("div").filter({ hasText: "Indexed products" }).locator("dd"))
    .toHaveText(stats.indexed_skus.toLocaleString("en-US"));
  await expect(facts.locator("div").filter({ hasText: "Active allergen recalls" }).locator("dd"))
    .toHaveText(stats.active_recalls.toLocaleString("en-US"));
  await expect(page.locator("#recalls").getByRole("link", { name: /FDA event 900000/ }))
    .toHaveAttribute("href", /event_id/);
  const searchTab = page.getByRole("tab", { name: "Search", exact: true });
  await searchTab.focus();
  await searchTab.press("ArrowRight");
  await expect(page.getByRole("tab", { name: "Stats" })).toBeFocused();
  await expect(page.getByRole("tabpanel")).toContainText("/v1/stats");
  await page.getByLabel("Pack string decoder").fill("4/5 LB");
  await expect(page.locator("li").filter({ hasText: "Total in case" })).toContainText("20 lb");
});

test("GS1 Digital Link preserves leading zeros and resolves to the product page", async ({ request }) => {
  const result = await request.get("/01/" + gtin, { maxRedirects: 0 });
  expect(result.status()).toBe(307);
  expect(result.headers().location).toBe("/product/" + slug);
  expect((await request.get("/01/123")).status()).toBe(404);
});
