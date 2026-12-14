import type { Bound, Dag, Diet, Graph, Reading } from "../types/api";
export const titleCase = (s: string) =>
  s.replaceAll("_", " ").replaceAll("-", " ");
export const ingredient = (s: string) => titleCase(s.split(":").at(-1) ?? s);
export const showNumber = (v: number) =>
  Intl.NumberFormat("en-US", { maximumFractionDigits: 2 }).format(v);
export const unit = (n: string) =>
  n === "calories" ? "kcal" : (n.split("_").at(-1) ?? "");
export function bounds(diets: Diet[]) {
  const result: Record<
    string,
    Bound & { min_source?: string; max_source?: string }
  > = {};
  for (const d of diets)
    for (const [n, b] of Object.entries(d.rules.per_meal_nutrient_envelope)) {
      const r = (result[n] ??= {});
      if (b.minimum !== undefined && b.minimum > (r.minimum ?? -Infinity)) {
        r.minimum = b.minimum;
        r.min_source = d.canonical_uri;
      }
      if (b.maximum !== undefined && b.maximum < (r.maximum ?? Infinity)) {
        r.maximum = b.maximum;
        r.max_source = d.canonical_uri;
      }
    }
  return result;
}
export function matchesBounds(d: Dag, diet: Diet) {
  return Object.entries(diet.rules.per_meal_nutrient_envelope).every(
    ([n, b]) => {
      const v = d.revision.nutrition_per_serving[n];
      return (
        v != null &&
        v >= (b.minimum ?? -Infinity) &&
        v <= (b.maximum ?? Infinity)
      );
    },
  );
}
export function scaleGraph(g: Graph, base: number, target: number): Graph {
  return {
    ...g,
    nodes: g.nodes.map((n) => {
      const factor = (target / base) ** (n.scaling_exponent ?? 1);
      return {
        ...n,
        ...("quantity" in n ? { quantity: n.quantity * factor } : {}),
        ...("servings" in n ? { servings: n.servings * factor } : {}),
        ...(n.expanded_graph && n.type === "SUB_RECIPE"
          ? { expanded_graph: scaleGraph(n.expanded_graph, 1, factor) }
          : {}),
        ...(n.output_mass_g ? { output_mass_g: n.output_mass_g * factor } : {}),
      };
    }),
  };
}
export function holdSeconds(readings: Reading[]) {
  let since = 0,
    last = 0;
  for (const r of readings) {
    const t = Date.parse(r.event.observed_at);
    if (t <= last) continue;
    if (r.event.value < 74) {
      since = 0;
    } else if (!since || t - last > 5000) {
      since = t;
    }
    last = t;
  }
  return since ? (last - since) / 1000 : 0;
}
export const presets = {
  general: { label: "General diner", body: {} },
  cardiac: {
    label: "Heart healthy · diabetic · tree nut exclusion",
    body: {
      linked_diet_uris: [
        "kf:diet:fimc-diabetic-friendly",
        "kf:diet:fimc-heart-healthy",
      ],
      safety_boundaries: {
        allergies: [{ allergen: "tree_nuts", cross_contact_zero: true }],
        reheat_equipment: ["MICROWAVE"],
      },
    },
  },
  texture: {
    label: "Renal ESKD · IDDSI level 6",
    body: {
      linked_diet_uris: ["kf:diet:fimc-renal-eskd"],
      safety_boundaries: { iddsi: { food_level: 6 } },
    },
  },
  isolated: {
    label: "Gluten and dairy exclusion",
    body: {
      safety_boundaries: {
        allergies: ["gluten", "milk"].map((allergen) => ({
          allergen,
          cross_contact_zero: true,
        })),
      },
    },
  },
};
export type Preset = keyof typeof presets;

// Expansion responses nest a complete graph under each pinned sub-recipe.
// Qualify local IDs before drawing them, including repeated uses of the same recipe.
export function expandedView(
  graph: Graph,
  isOpen: (id: string) => boolean,
): Graph {
  const nodes: Graph["nodes"] = [],
    edges: Graph["edges"] = [];
  function visit(g: Graph, prefix: string) {
    for (const edge of g.edges)
      edges.push({
        ...edge,
        from_node_id: prefix + edge.from_node_id,
        to_node_id: prefix + edge.to_node_id,
      });
    for (const n of g.nodes) {
      const id = prefix + n.node_id;
      nodes.push({ ...n, node_id: id });
      if (n.expanded_graph && isOpen(id)) {
        visit(n.expanded_graph, id + "/");
        for (const output of n.expanded_graph.nodes.filter(
          (n) => n.type === "CONSUMPTION",
        ))
          edges.push({
            type: "PRECEDES",
            from_node_id: id + "/" + output.node_id,
            to_node_id: id,
          });
      }
    }
  }
  visit(graph, "");
  return { nodes, edges };
}
export function declaresTexture(graph: Graph, level: number) {
  const outputs = graph.nodes.filter((n) => n.type === "CONSUMPTION");
  return (
    outputs.length > 0 &&
    outputs.every((n) => {
      const c = n.exit_criteria;
      return (
        c?.iddsi_food_level === level ||
        c?.iddsi_drink_level === level ||
        c?.food_level === level
      );
    })
  );
}
