-- Run as the migration owner after creating these two login roles and applying Alembic.
BEGIN;
GRANT CONNECT ON DATABASE knownfood TO knownfood_api, knownfood_ingest;
GRANT USAGE ON SCHEMA canonical_core TO knownfood_api, knownfood_ingest;
GRANT SELECT ON ALL TABLES IN SCHEMA canonical_core TO knownfood_api;
GRANT INSERT ON canonical_core.api_keys, canonical_core.api_usage_events,
  canonical_core.review_decisions, canonical_core.product_formulations,
  canonical_core.formulation_ingredient_edges, canonical_core.allergen_assessments TO knownfood_api;
GRANT UPDATE (status_code) ON canonical_core.api_usage_events TO knownfood_api;
-- Row locks used for metering and reviews require UPDATE privilege on at least one column.
GRANT UPDATE (id) ON canonical_core.api_keys TO knownfood_api;
GRANT UPDATE (updated_at) ON canonical_core.canonical_products TO knownfood_api;
GRANT UPDATE (is_current,effective_to) ON canonical_core.product_formulations TO knownfood_api;
GRANT SELECT, INSERT ON canonical_core.brands, canonical_core.canonical_products,
  canonical_core.product_identifiers, canonical_core.product_formulations,
  canonical_core.ingredient_nodes, canonical_core.formulation_ingredient_edges,
  canonical_core.allergen_assessments, canonical_core.evidence_artifacts,
  canonical_core.recall_events, canonical_core.recall_products, canonical_core.price_estimates TO knownfood_ingest;
GRANT UPDATE ON canonical_core.brands, canonical_core.canonical_products, canonical_core.recall_events TO knownfood_ingest;
GRANT UPDATE (is_current,effective_to) ON canonical_core.product_formulations TO knownfood_ingest;
GRANT SELECT, INSERT, UPDATE ON canonical_core.ingest_checkpoints TO knownfood_ingest;
GRANT SELECT, INSERT, UPDATE ON
  canonical_core.diet_authority_profiles,
  canonical_core.diet_protocols,
  canonical_core.diet_conflict_resolutions,
  canonical_core.diet_drug_interactions,
  canonical_core.diet_ingredient_rules,
  canonical_core.diet_nutrient_bounds,
  canonical_core.diet_process_rules,
  canonical_core.product_diet_evaluations TO knownfood_ingest;
GRANT INSERT, UPDATE ON canonical_core.product_diet_evaluations TO knownfood_api;
GRANT UPDATE (diet_additive_flags_jsonb) ON canonical_core.product_formulations TO knownfood_ingest;
GRANT UPDATE (diet_compounds_jsonb) ON canonical_core.ingredient_nodes TO knownfood_ingest;
GRANT SELECT ON canonical_core.evidence_references, canonical_core.debunked_myths,
  canonical_core.plating_operations, canonical_core.pairing_rules, canonical_core.vessel_profiles,
  canonical_core.pigment_reference_profiles, canonical_core.plate_audit_fixtures TO knownfood_ingest;
GRANT INSERT ON canonical_core.plating_requests TO knownfood_api;
COMMIT;
