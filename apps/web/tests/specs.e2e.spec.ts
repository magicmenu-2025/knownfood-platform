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
