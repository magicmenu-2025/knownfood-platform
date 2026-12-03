import { test, expect } from "@playwright/test";
const bowl = "/dags/herb-roasted-chicken-farro-bowl";
test("catalog applies public tier, diet bounds and strict free-from filters", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByLabel("Search recipes").fill("chicken");
  await page.getByLabel("Minimum trust tier").selectOption("1");
  await page.getByLabel("Diet preset").selectOption("fimc-diabetic-friendly");
  await page.getByRole("button", { name: "tree nuts", exact: true }).click();
  await expect(page.locator("article.recipe")).toHaveCount(1);
  await expect(
    page.getByRole("heading", { name: "Pepita & herb chicken bowl" }),
  ).toBeVisible();
  await expect(page.getByText("tree nuts · FREE FROM").first()).toBeVisible();
});
test("recipe scales SI masses and verifies detached Ed25519 signature", async ({
  page,
}) => {
  await page.goto(bowl);
  await expect(
    page.locator(".flow-card").filter({ hasText: "chicken thigh" }),
  ).toContainText("700 g");
  await page.getByRole("button", { name: "200", exact: true }).click();
  await expect(
    page.locator(".flow-card").filter({ hasText: "chicken thigh" }),
  ).toContainText("35,000 g");
  const verified = page.waitForResponse((r) => r.url().endsWith("/verify"));
  await page.getByRole("button", { name: /Tier 3/ }).click();
  expect((await (await verified).json()).valid_attestations).toBe(1);
  await expect(page.getByRole("dialog")).toContainText(
    "Ed25519 signature verified",
  );
});
test("persona applies pepita swap and texture overlay without disclosing private fields", async ({
  page,
}) => {
  await page.goto(bowl);
  await page.getByRole("button", { name: "Evaluate recipe" }).click();
  await expect(
    page.getByText("ADAPTED_COMPLIANT", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText(/Scoped Token Verified: 0 diagnosis/),
  ).toBeVisible();
  await expect(page.locator(".flow-card.adapted")).toContainText("pepitas");
  expect(await page.locator("body").innerText()).not.toMatch(
    /patient_name|owner_subject_id|fhir_nutrition_order_refs|\bmrn\b|\bdob\b|E11\.9/i,
  );
  await page
    .getByRole("button", { name: "Preview multi-channel offers" })
    .click();
  await expect(page.getByText(/BROADLINE WHOLESALE/)).toBeVisible();
  await page.getByLabel("Persona or token").selectOption("texture");
  await page.getByRole("button", { name: "Evaluate recipe" }).click();
  await expect(page.getByText(/IDDSI L6: ≤ 15mm/).first()).toBeVisible();
});
test("union graph review shows semantic delta and permits a single merge", async ({
  page,
}) => {
  await page.goto(bowl + "/compare");
  await expect(page.locator(".flow-card.added")).toContainText("+ ADDED");
  await expect(page.locator(".flow-card.modified")).toContainText("~ MODIFIED");
  await expect(page.getByText(/sodium mg · .*Δ/)).toBeVisible();
  await page.getByRole("link", { name: "PR queue" }).click();
  await page.getByRole("button", { name: "Merge pull request" }).click();
  await expect(page.getByText("MERGED", { exact: true })).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Merge pull request" }),
  ).toBeDisabled();
});
test("therapeutic and strict keto bounds identify the exact conflict", async ({
  page,
}) => {
  await page.goto("/diets");
  await page.getByRole("button", { name: "Diabetic friendly" }).click();
  await page.getByRole("button", { name: "Strict Keto" }).click();
  await page.getByRole("button", { name: "Check constraints" }).click();
  await expect(page.locator(".alert[role=alert]")).toContainText(
    "NEEDS_RD_REVIEW",
  );
  await expect(page.locator(".alert[role=alert]")).toContainText(
    "45 g minimum",
  );
  await expect(page.locator(".alert[role=alert]")).toContainText(
    "20 g maximum",
  );
});
test("thermal ramp reaches continuous hold, cook proof and R4 Observation", async ({
  page,
}) => {
  await page.goto("/ops/twins/kitchen");
  await page.getByRole("button", { name: "Run Demo Thermal Ramp" }).click();
  await expect(page.getByText("Demo ramp complete")).toBeVisible();
  await expect(page.getByText(/Core hold · 20 s/)).toBeVisible();
  await expect(
    page.getByText("HACCP_COOK_TEMP · PASS", { exact: false }).first(),
  ).toBeVisible();
  await expect(
    page.getByRole("status").filter({ hasText: "Tier 2 · Telemetry-proven" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "View FHIR observation" }).click();
  const data = JSON.parse(
    await page.getByRole("dialog").locator("pre").innerText(),
  );
  expect(data.resourceType).toBe("Observation");
  expect(data.identifier[0].value).toBe("B");
  expect(data.extension[0].valueString).toMatch(/^[a-f0-9]{64}$/);
  await expect(
    page
      .locator(".proof .uri")
      .filter({ hasText: data.extension[0].valueString })
      .first(),
  ).toBeAttached();
});
test("restaurant handoff returns printable card with verified incoming SKU, lot and tariffs", async ({
  page,
}) => {
  await page.goto("/reserve/kitchen");
  await page.getByLabel("Reservation time").fill("2027-04-01T18:00");
  await page.getByLabel(/hybrid split/).check();
  await page.getByRole("button", { name: "Submit persona handoff" }).click();
  await expect(
    page.getByRole("heading", { name: "Chef Safe-Plate Prep Card" }),
  ).toBeVisible();
  await expect(page.locator("article")).toContainText("LOT-2026-1201-GF");
  await expect(page.locator("article")).toContainText(
    "guest $7.00 / restaurant $5.00",
  );
  await expect(page.getByLabel("FSMA lot QR code")).toBeVisible();
  const pdf = await page.pdf({ format: "Letter" });
  expect(pdf.toString("latin1").match(/\/Type \/Page\b/g)).toHaveLength(1);
  await page.emulateMedia({ media: "print" });
  await expect(page.getByRole("button", { name: "Print card" })).toBeHidden();
});
test("consolidated 2 PM courier splits a single fee across eligible kitchen stops", async ({
  page,
}) => {
  await page.goto("/ops/twins/kitchen");
  await page
    .getByLabel("South Denver Partner Kitchen", { exact: true })
    .check();
  await page.getByRole("button", { name: "Consolidate prep window" }).click();
  await expect(page.getByText(/south-denver · Finalized/)).toBeVisible();
  await expect(page.getByText(/· \$6\.00$/)).toHaveCount(2);
});
test("a rejected token stays private and never produces a verified badge", async ({
  page,
}) => {
  await page.goto(bowl);
  await page.getByLabel("Persona or token").selectOption("token");
  await page
    .getByLabel("Scoped constraint token", { exact: true })
    .fill("not-a-valid-scope");
  await page.getByRole("button", { name: "Evaluate recipe" }).click();
  await expect(page.getByText(/Use a demo preset here/)).toBeVisible();
  await expect(page.getByText(/Scoped Token Verified/)).toHaveCount(0);
});
test("mobile navigation fits the viewport and a contributor can rate and fork", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto("/");
  await expect(page.locator("article.recipe").first()).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
  await page.goto(bowl);
  await page.getByRole("button", { name: /· Rate/ }).click();
  await page.getByRole("button", { name: "Rate 5 stars" }).click();
  await expect(page.getByRole("button", { name: "Rate 5 stars" })).toBeHidden();
  await page.getByRole("button", { name: "Fork", exact: true }).click();
  await page.getByLabel("New recipe slug").fill("my-recipe-fork");
  await page.getByRole("button", { name: "Create fork" }).click();
  await expect(page).toHaveURL(/\/dags\/my-recipe-fork$/);
  await expect(page.getByRole("heading", { name: /\(fork\)/ })).toBeVisible();
});
test("expanding a pinned sub-recipe shows and scales its own ingredients", async ({
  page,
}) => {
  await page.goto(bowl);
  await page
    .getByRole("button", { name: "Expand sub-recipe", exact: true })
    .click();
  const orange = page.locator(".flow-card").filter({ hasText: "orange juice" });
  await expect(orange).toContainText("150 g");
  await page.getByRole("button", { name: "200", exact: true }).click();
  await expect(orange).toContainText("7,500 g");
  await page
    .getByRole("button", { name: "Collapse sub-recipe", exact: true })
    .click();
  await expect(orange).toHaveCount(0);
});
