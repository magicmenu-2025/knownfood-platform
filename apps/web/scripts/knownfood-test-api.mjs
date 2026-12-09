/**
 * Deterministic, loopback-only KnownFood API fixture for the browser suite.
 * All products, evidence, recalls and credentials below are synthetic.
 * Primary record: f0000000-0000-4000-8000-000000000001
 * Slug: fixture-pantry-oat-blend. No upstream requests or persistent writes.
 */
import { createServer } from "node:http";
import { createHash } from "node:crypto";

const fixture = "knowingfood-browser-fixture-v1";
const fakeKey = "kf_test_only_not_a_real_credential";
const productId = "f0000000-0000-4000-8000-000000000001";
const updated = "2026-11-01T12:00:00Z";
const created = "2026-10-01T12:00:00Z";
const gtin = "00000000000017";
const hash = (value) => createHash("sha256").update(JSON.stringify(value)).digest("hex");
const evidence = [1, 2].map((version) => ({
  id: `f3000000-0000-4000-8000-00000000000${version}`,
  source_system: `synthetic_fixture_label_v${version}`,
  source_url: `https://example.invalid/synthetic-label-v${version}`,
  license_tier: "PUBLIC_FACTUAL_CLEAN",
  retrieved_at: version === 1 ? created : updated,
  checksum: hash([fixture, version]),
}));
const ingredientNodes = [{
  id: "f2000000-0000-4000-8000-000000000001",
  name: "Fixture rolled oats",
  description: "Synthetic ingredient used only by browser tests",
  linked_fdc_generic_id: 900001,
}];
const ingredientEdges = [{
  parent_node_id: null,
  child_node_id: ingredientNodes[0].id,
  order_index: 0,
  depth: 0,
  is_sub_ingredient: false,
}];
function assessment(allergen, state, tier, version) {
  return {
    allergen_code: allergen,
    state,
    source_code_raw: state === "NOT_INTENTIONALLY_INCLUDED" ? "NII" : state === "CONTAINS" ? "C" : "synthetic_fixture_attestation",
    confidence_score: 0.9,
    verification_tier: tier,
    evidence_id: evidence[version - 1].id,
  };
}
function formulation(version) {
  const current = version === 2;
  const value = {
    id: `f1000000-0000-4000-8000-00000000000${version}`,
    product_id: productId,
    version_num: version,
    effective_from: current ? updated : created,
    effective_to: current ? null : updated,
    is_current: current,
    ingredient_statement_raw: current ? "Fixture rolled oats." : "Fixture rolled oats, milk.",
    nutrition_jsonb: {
      per_serving: {
        calories: current ? 0 : 80,
        sodium_mg: current ? 0 : 15,
        potassium_mg: null,
        phosphorus_mg: null,
        protein_g: 3,
        carbs_g: 12,
        fiber_g: 2,
      },
      per_100g: { calories: 240, sodium_mg: 0, potassium_mg: null, protein_g: 9 },
      anomaly_flags: [],
    },
    fdc_nutrition_source: current ? {
      fdc_id: 900002,
      record_url: "https://fdc.nal.usda.gov/food-details/900002/nutrients",
      retrieved_at: updated,
      evidence_id: evidence[1].id,
      checksum: evidence[1].checksum,
      fields: { "per_serving.calories": { field: "labelNutrients.calories.value" } },
    } : null,
    storage_profile_jsonb: { zone: "ambient", handling_flags: [], confidence: 0.9 },
    packaging_hierarchy_jsonb: {
      pack_string_raw: "6/500 G",
      pricing_uom: "CS",
      sales_uom: "CS",
      each_uom: "EA",
      is_catch_weight: false,
      case: {
        inner_packs_per_case: 6,
        inner_pack: {
          consumer_units_per_inner: 1,
          consumer_unit: { serving: { quantity: 30, unit: "g" } },
        },
      },
    },
    license_tier: "PUBLIC_FACTUAL_CLEAN",
    source_evidence_id: evidence[version - 1].id,
    anomaly_flags: [],
    ingredient_nodes: ingredientNodes,
    ingredient_edges: ingredientEdges,
    allergen_assessments: current ? [
      assessment("milk", "VERIFIED_FREE_FROM", "rd_reviewed", version),
      // A generic legacy verification is deliberately insufficient for the UI's strict badge.
      assessment("sesame", "VERIFIED_FREE_FROM", "verified", version),
      assessment("soybeans", "NOT_INTENTIONALLY_INCLUDED", "source_reported", version),
    ] : [assessment("milk", "CONTAINS", "source_reported", version)],
  };
  return { ...value, content_hash: hash(value) };
}
const versions = [formulation(2), formulation(1)];
const domains = [
  ["food", "Fixture Pantry Oat Blend", "fixture-pantry-oat-blend"],
  ["beverage", "Fixture Sparkling Water", "fixture-sparkling-water"],
  ["supplement", "Fixture Nutrition Supplement", "fixture-nutrition-supplement"],
  ["non_food_disposable", "Fixture Paper Plate", "fixture-paper-plate"],
  ["non_food_chemical", "Fixture Kitchen Detergent", "fixture-kitchen-detergent"],
  ["non_food_equipment", "Fixture Serving Ladle", "fixture-serving-ladle"],
];
const products = domains.map(([item_domain, canonical_name, slug], index) => ({
  id: `f0000000-0000-4000-8000-00000000000${index + 1}`,
  slug,
  item_domain,
  canonical_name,
  short_description: "Synthetic fixture. Not a commercial product or a food safety claim.",
  brand: { id: "f5000000-0000-4000-8000-000000000001", canonical_name: "Fixture Test Kitchen" },
  category_path: [item_domain, "synthetic_fixtures"],
  is_retail: true,
  is_foodservice: true,
  status: "active",
  created_at: created,
  updated_at: updated,
  identifiers: index === 0 ? [{ identifier_type: "GTIN_14", identifier_value: gtin, namespace: "GS1", confidence: 1 }] : [],
  formulation: index === 0 ? versions[0] : null,
  evidence: index === 0 ? evidence : [],
  price_estimates: [],
  recalls: [],
}));
const recalls = [{
  id: "f4000000-0000-4000-8000-000000000001",
  recall_number: null,
  fda_event_id: "900000",
  classification: "Class I",
  status: "Ongoing",
  reason_for_recall: "Synthetic fixture recall: undeclared wheat. Not a real recall.",
  report_date: "2026-11-01",
  evidence_id: evidence[0].id,
}];
const reply = (res, status, data) => {
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "X-KnownFood-Test-Fixture": fixture,
  });
  res.end(JSON.stringify(data));
};
const windowed = (items, params) => {
  const offset = Math.max(0, Number(params.get("offset")) || 0);
  const limit = Math.max(1, Math.min(100, Number(params.get("limit")) || 20));
  return items.slice(offset, offset + limit);
};
async function readBody(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > 200_000) throw new Error("Fixture request too large");
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
}

const server = createServer(async (req, res) => {
  try {
    const url = new URL(req.url || "/", "http://127.0.0.1:4020");
    const path = url.pathname;
    const params = url.searchParams;
    if (req.method === "GET" && path === "/v1/gs1/01/" + gtin) {
      return reply(res, 200, { product_id: productId, slug: products[0].slug });
    }
    if (req.method === "GET" && path === "/health") {
      return reply(res, 200, { status: "ok", fixture });
    }
    if (req.method === "GET" && path === "/v1/search") {
      const query = (params.get("q") || "").toLowerCase();
      const excluded = params.getAll("exclude_allergens");
      const allowNii = params.get("allow_nii") === "true";
      const matches = products.filter((product) => {
        if (query && query !== "__knownfood_fixture__" && !product.canonical_name.toLowerCase().includes(query)) return false;
        if (params.get("item_domain") && params.get("item_domain") !== product.item_domain) return false;
        if (params.get("channel") === "retail" && !product.is_retail) return false;
        if (params.get("channel") === "foodservice" && !product.is_foodservice) return false;
        return excluded.every((code) => {
          const a = product.formulation?.allergen_assessments.find((item) => item.allergen_code === code);
          return a && ((a.state === "VERIFIED_FREE_FROM" && ["rd_reviewed", "brand_attested"].includes(a.verification_tier)) || (allowNii && a.state === "NOT_INTENTIONALLY_INCLUDED"));
        });
      });
      return reply(res, 200, {
        fixture,
        results: windowed(matches, params).map((product) => ({ id: product.id, slug: product.slug, name: product.canonical_name, item_domain: product.item_domain, category_path: product.category_path })),
        allergen_filter: { allow_nii: allowNii, exclude_allergens: excluded },
      });
    }
    if (req.method === "GET" && path === "/v1/stats") {
      return reply(res, 200, { indexed_skus: 6, verified_formulations: 1, active_recalls: 1 });
    }
    if (req.method === "GET" && path === "/v1/recalls") {
      const matches = params.get("allergen") && params.get("allergen") !== "wheat" ? [] : recalls;
      return reply(res, 200, { results: windowed(matches, params) });
    }
    if (req.method === "GET" && path === "/v1/sitemap/manifest") {
      // Three-entry fixture shards exercise a multi-shard index with only six records.
      return reply(res, 200, { total_products: 6, shard_size: 3, total_shards: 2, last_modified: updated });
    }
    const shardMatch = /^\/v1\/sitemap\/shards\/(0|[1-9]\d*)$/.exec(path);
    if (req.method === "GET" && shardMatch) {
      const index = Number(shardMatch[1]);
      if (index > 1) return reply(res, 404, { detail: "Unknown fixture shard" });
      const items = products.slice(index * 3, index * 3 + 3).map(({ slug, updated_at }) => ({ slug, updated_at }));
      return reply(res, 200, { shard_index: index, count: items.length, items });
    }
    const productMatch = /^\/v1\/products\/([^/]+)(?:\/(versions|graph))?$/.exec(path);
    if (req.method === "GET" && productMatch) {
      const product = products.find((item) => item.id === productMatch[1] || item.slug === productMatch[1]);
      if (!product) return reply(res, 404, { detail: "Unknown fixture product" });
      if (productMatch[2] === "versions") return reply(res, 200, { versions: product.formulation ? versions : [], evidence: product.evidence });
      if (productMatch[2] === "graph") {
        if (!product.formulation) return reply(res, 404, { detail: "No current formulation" });
        return reply(res, 200, { formulation_id: product.formulation.id, ingredient_nodes: product.formulation.ingredient_nodes, ingredient_edges: product.formulation.ingredient_edges, root_ids: product.formulation.ingredient_edges.filter((edge) => edge.parent_node_id === null).map((edge) => edge.child_node_id), allergen_assessments: product.formulation.allergen_assessments, evidence: product.evidence });
      }
      return reply(res, 200, product);
    }
    if (req.method === "GET" && path === "/v1/keys/usage") {
      if (req.headers["x-api-key"] !== fakeKey) return reply(res, 401, { detail: "Synthetic fixture key required" });
      return reply(res, 200, { plan: "sandbox", monthly_quota: 500, rate_limit_rpm: 10 });
    }
    if (req.method === "POST" && path === "/v1/keys") {
      await readBody(req);
      return reply(res, 201, { api_key: fakeKey, prefix: fakeKey.slice(0, 12), tier: "FREE", monthly_quota: 500, rate_limit_rpm: 10, fixture });
    }
    if (req.method === "POST" && path === "/v1/resolve/batch") {
      if (req.headers["x-api-key"] !== fakeKey) return reply(res, 401, { detail: "Synthetic fixture key required" });
      const body = await readBody(req);
      if (!Array.isArray(body.items) || body.items.length < 1 || body.items.length > 100) return reply(res, 422, { detail: "Supply 1–100 synthetic fixture items" });
      return reply(res, 200, { results: body.items.map((item, line_index) => ({
        line_index,
        matches: item.gtin === gtin ? [{ product_id: productId, match_confidence: 1, match_method: "exact_gtin", item_domain: "food", pds: products[0], allergen_states: Object.fromEntries(versions[0].allergen_assessments.map((a) => [a.allergen_code, a.state])), ingredient_dag_summary: { nodes: 1, edges: 1 } }] : [],
      })) });
    }
    return reply(res, 404, { detail: "Unknown fixture route" });
  } catch {
    return reply(res, 400, { detail: "Invalid synthetic fixture request" });
  }
});

server.listen(4020, "127.0.0.1", () => {
  process.stdout.write("KnownFood synthetic test API listening on http://127.0.0.1:4020\n");
});
for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => server.close(() => process.exit(0)));
}
