import { expect, test } from "vitest";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { foodPlans } from "../src/lib/food-plans";
import { contactHref } from "../src/lib/site";

test("the sandbox states the enforced credit and batch limits", () => {
  const sandbox = foodPlans.find(plan => plan.start === "self_serve");
  expect(sandbox?.allowance).toBe("500 credits/month · 50/day · 10 RPM · batch max 5");
  expect(foodPlans.filter(plan => plan.start === "contact")).toHaveLength(5);
});

test("contact links fall back locally or encode the subject for the configured mailbox", () => {
  expect(contactHref("API plans", "")).toBe("/contribute");
  expect(contactHref("API & terms", "team@example.org")).toBe("mailto:team@example.org?subject=API%20%26%20terms");
});

test("deployment origins stay out of page and component source", () => {
  for (const file of readdirSync("src", { recursive: true, withFileTypes: true })) {
    if (!file.isFile() || !/\.tsx?$/.test(file.name)) continue;
    const path = join(file.parentPath, file.name);
    const source = readFileSync(path, "utf8");
    if (path !== "src/lib/site.ts") expect(source, path).not.toMatch(/https?:\/\/(?:api\.)?knowing\.food/i);
  }
});
