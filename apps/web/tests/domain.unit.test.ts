import { describe, expect, it, vi } from "vitest";
import seed from "@kitchen-demo/seed.json";
import {
  bounds,
  holdSeconds,
  matchesBounds,
  scaleGraph,
} from "../src/lib/domain";
import type { Dag, Diet, Reading } from "../src/types/api";
import { cardTicket } from "../src/lib/server";
vi.mock("server-only", () => ({}));
const dags = seed.dags as unknown as Dag[],
  diets = seed.diets as unknown as Diet[];
describe("compiler projections", () => {
  it("preserves the original SI graph and applies scaling exponents", () => {
    const graph = structuredClone(dags[1].revision.graph),
      node = graph.nodes.find((n) => n.type === "INGREDIENT")!;
    node.scaling_exponent = 0.5;
    const scaled = scaleGraph(graph, 4, 100).nodes.find(
      (n) => n.node_id === node.node_id,
    )!;
    expect(scaled.type === "INGREDIENT" && scaled.quantity).toBe(
      node.quantity * 5,
    );
  });
  it("requires reported nutrients for every published bound", () => {
    expect(matchesBounds(dags[3], diets[0])).toBe(true);
    expect(
      matchesBounds(
        {
          ...dags[3],
          revision: { ...dags[3].revision, nutrition_per_serving: {} },
        },
        diets[0],
      ),
    ).toBe(false);
  });
  it("retains both sources for a conflicting minimum and maximum", () => {
    const keto = {
      ...diets[0],
      canonical_uri: "demo:keto",
      rules: { per_meal_nutrient_envelope: { carbs_g: { maximum: 20 } } },
    };
    expect(bounds([keto, diets[0]]).carbs_g).toEqual({
      minimum: 45,
      maximum: 20,
      min_source: diets[0].canonical_uri,
      max_source: "demo:keto",
    });
  });
  it("resets the core hold after a missing observation or cold sample", () => {
    const r = seed.readings[0] as Reading;
    const samples = (pairs: number[][]) =>
      pairs.map(([t, value]) => ({
        ...r,
        event: {
          ...r.event,
          value,
          observed_at: new Date(100000 + t * 1000).toISOString(),
        },
      }));
    expect(
      holdSeconds(
        samples([
          [0, 74],
          [5, 75],
          [10, 75],
          [15, 75],
        ]),
      ),
    ).toBe(15);
    expect(
      holdSeconds(
        samples([
          [0, 74],
          [7, 75],
          [8, 73],
          [10, 75],
        ]),
      ),
    ).toBe(0);
  });
  it("binds a guest prep-card capability to its kitchen, card, and expiry", () => {
    const a = cardTicket("secret", "kitchen", "a", 10);
    expect(a).not.toBe(cardTicket("secret", "kitchen", "b", 10));
    expect(a).not.toBe(cardTicket("secret", "other", "a", 10));
    expect(a).not.toBe(cardTicket("secret", "kitchen", "a", 11));
  });
});
it("requires every served output to declare the selected IDDSI level", async () => {
  const { declaresTexture } = await import("../src/lib/domain");
  const serve = {
    node_id: "service",
    type: "CONSUMPTION",
    service_mode: "IMMEDIATE",
    servings: 1,
    exit_criteria: { iddsi_food_level: 6 },
  } as const;
  expect(declaresTexture({ nodes: [serve], edges: [] }, 6)).toBe(true);
  expect(
    declaresTexture(
      {
        nodes: [serve, { ...serve, node_id: "second", exit_criteria: {} }],
        edges: [],
      },
      6,
    ),
  ).toBe(false);
});
