import { test, expect } from "@playwright/test";

test("a reviewer finds a specification and comments on the chosen clause", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/specs/stack1/");
  await page.getByLabel("Search specifications").fill("KFS-3110-0001");
  await expect(page.getByRole("status")).toContainText("1 of 67");
  await page.locator("#library li a").click();
  await page
    .getByText("Method, evidence and sources", { exact: true })
    .first()
    .click();
  await expect(
    page.getByText("Buyer technical reviewer", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("link", { name: "Comment on KFS-3110-0001.01 →", exact: true })
    .click();
  await page
    .getByLabel("Your comment")
    .fill("Please clarify the pack verification rule.");
  await page.route("**/api/spec-feedback", async (route) => {
    expect(route.request().postDataJSON()).toMatchObject({
      record: "KFS-3110-0001",
      clause: "KFS-3110-0001.01",
    });
    await route.fulfill({ json: { receipt: "example-receipt" }, status: 201 });
  });
  await page.getByRole("button", { name: "Send comment" }).click();
  await expect(page.getByRole("status")).toContainText("example-receipt");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});

test("Stack 2 configuration search opens the identified table row and preserves feedback scope", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/specs/stack2/");
  await expect(page.getByRole("status")).toContainText("82 of 82");
  await page.getByLabel("Search specifications").fill("KFS-3101-0001");
  await expect(page.getByRole("status")).toContainText("1 of 82");
  await page.locator("#library li a").click();
  await expect(page).toHaveURL(/kfs-3101#KFS-3101-0001$/);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page
    .getByRole("link", { name: "Comment on KFS-3101-0001", exact: true })
    .click();
  await page
    .getByLabel("Your comment")
    .fill("Please clarify the sampling frequency.");
  await page.route("**/api/spec-feedback", async (route) => {
    expect(route.request().postDataJSON()).toMatchObject({
      stack: 2,
      record: "KFS-3101",
      clause: "KFS-3101-0001",
    });
    await route.fulfill({ json: { receipt: "stack2-test" }, status: 201 });
  });
  await page.getByRole("button", { name: "Send comment" }).click();
  await page.getByRole("link", { name: /Return to Stack 2/ }).click();
  await page.getByRole("link", { name: /Open resources/ }).click();
  await page
    .getByText("Invalid example · self-declared listing claiming IDENTICAL", {
      exact: true,
    })
    .click();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
