import { expect, test } from "vitest";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { foodPlans } from "../src/lib/food-plans";
import { contactHref } from "../src/lib/site";

test("the sandbox shows the issued quota and no plan promises planned services or checkout", () => {
  const sandbox = foodPlans.find(plan => plan.start === "self_serve");
  expect(sandbox?.allowance).toContain("5,000");
  expect(sandbox?.allowance).toContain("60");
  for (const plan of foodPlans) {
    expect(Object.values(plan).join(" ")).not.toMatch(/MCP|UPF|FSMA|recipes\/analyze|snapshot|label[ -]photo|renal|cardiac|buy|subscribe|trial/i);
  }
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
    expect(source, path).not.toMatch(/knownfood\.org|knowingfood\.com|knowing\.food/i);
    if (!["src/lib/site.ts", "src/lib/stack3.ts"].includes(path)) {
      expect(source, path).not.toMatch(/knowingfood\.org/i);
    }
  }
});
