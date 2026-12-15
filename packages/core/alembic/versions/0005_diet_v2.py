"""Diet protocol references, evidence-backed bounds and formulation facets."""

from alembic import op

revision = "0005_diet_v2"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """ALTER TABLE canonical_core.ingredient_nodes ADD COLUMN diet_compounds_jsonb JSONB"""
    )
    op.execute(
        """ALTER TABLE canonical_core.product_formulations ADD COLUMN diet_additive_flags_jsonb JSONB"""
    )
    op.execute("""CREATE OR REPLACE FUNCTION canonical_core.guard_version() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            IF NEW IS NOT DISTINCT FROM OLD THEN RETURN NEW; END IF;
            IF OLD.is_current AND NEW.is_current AND
                (to_jsonb(NEW) - 'diet_additive_flags_jsonb') =
                (to_jsonb(OLD) - 'diet_additive_flags_jsonb') THEN RETURN NEW; END IF;
            IF NOT OLD.is_current OR NEW.is_current OR
                (to_jsonb(OLD) - 'is_current' - 'effective_to') IS DISTINCT FROM
                (to_jsonb(NEW) - 'is_current' - 'effective_to') THEN
                RAISE EXCEPTION 'insert a new formulation version' USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END $$""")
    op.execute("""CREATE TABLE canonical_core.diet_authority_profiles (
	profile_id UUID DEFAULT gen_random_uuid() NOT NULL,
	code VARCHAR(48) NOT NULL,
	issuing_body TEXT NOT NULL,
	document_title TEXT NOT NULL,
	publication_year SMALLINT NOT NULL,
	pedigree_tier VARCHAR(8) NOT NULL,
	license_tier VARCHAR(40) NOT NULL,
	evidence_artifact_id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (profile_id),
	CHECK (license_tier IN ('PUBLIC_DOMAIN_US_GOV','PUBLIC_FACTUAL_CLEAN','BRAND_CONTRIBUTED_COMMERCIAL','FIRST_PARTY_CANONICAL')),
	CHECK (pedigree_tier in ('KF-A','KF-B','KF-S','KF-U')),
	UNIQUE (code),
	FOREIGN KEY(evidence_artifact_id) REFERENCES canonical_core.evidence_artifacts (id)
)""")
    op.execute("""CREATE TABLE canonical_core.diet_protocols (
	protocol_id UUID DEFAULT gen_random_uuid() NOT NULL,
	kdp_code VARCHAR(24) NOT NULL,
	slug VARCHAR(80) NOT NULL,
	display_name TEXT NOT NULL,
	category VARCHAR(32) NOT NULL,
	precedence_tier SMALLINT NOT NULL,
	evidence_pedigree VARCHAR(8) NOT NULL,
	default_authority_profile_id UUID NOT NULL,
	requires_rd_supervision BOOLEAN DEFAULT false NOT NULL,
	is_modifier BOOLEAN DEFAULT false NOT NULL,
	fhir_snomed_code VARCHAR(32),
	icd10_codes TEXT[] DEFAULT '{}' NOT NULL,
	hcpcs_cpt_codes TEXT[] DEFAULT '{}' NOT NULL,
	nutrient_gap_alerts_jsonb JSONB DEFAULT '[]' NOT NULL,
	contraindications_jsonb JSONB DEFAULT '[]' NOT NULL,
	metadata_jsonb JSONB DEFAULT '{}' NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	license_tier VARCHAR(40) NOT NULL,
	evidence_artifact_id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (protocol_id),
	CHECK (license_tier IN ('PUBLIC_DOMAIN_US_GOV','PUBLIC_FACTUAL_CLEAN','BRAND_CONTRIBUTED_COMMERCIAL','FIRST_PARTY_CANONICAL')),
	CHECK (category in ('GLP1','CLINICAL','MTM','IDDSI','DRUG','RELIGIOUS','LIFESTAGE','PERFORMANCE','LIFESTYLE')),
	CHECK (precedence_tier BETWEEN 1 AND 6),
	CHECK (evidence_pedigree in ('KF-A','KF-B','KF-S','KF-U')),
	UNIQUE (kdp_code),
	UNIQUE (slug),
	FOREIGN KEY(default_authority_profile_id) REFERENCES canonical_core.diet_authority_profiles (profile_id),
	FOREIGN KEY(evidence_artifact_id) REFERENCES canonical_core.evidence_artifacts (id)
)""")
    op.execute("""CREATE TABLE canonical_core.diet_conflict_resolutions (
	resolution_id UUID DEFAULT gen_random_uuid() NOT NULL,
	conflict_code VARCHAR(64) NOT NULL,
	protocol_a_slug VARCHAR(80) NOT NULL,
	protocol_b_slug VARCHAR(80) NOT NULL,
	conflict_type VARCHAR(24) NOT NULL,
	winning_protocol_slug VARCHAR(80),
	resolved_bounds_override_jsonb JSONB NOT NULL,
	culinary_mitigation_jsonb JSONB NOT NULL,
	requires_rd_escalation BOOLEAN DEFAULT true NOT NULL,
	clinical_rationale TEXT NOT NULL,
	license_tier VARCHAR(40) NOT NULL,
	evidence_artifact_id UUID NOT NULL,
	PRIMARY KEY (resolution_id),
	CHECK (license_tier IN ('PUBLIC_DOMAIN_US_GOV','PUBLIC_FACTUAL_CLEAN','BRAND_CONTRIBUTED_COMMERCIAL','FIRST_PARTY_CANONICAL')),
	CHECK (conflict_type in ('HARD_INFEASIBILITY','SOFT_TENSION','PRECEDENCE_OVERRIDE')),
	CHECK (protocol_a_slug <> protocol_b_slug),
	CHECK (winning_protocol_slug IN (protocol_a_slug,protocol_b_slug)),
	UNIQUE (conflict_code),
	FOREIGN KEY(protocol_a_slug) REFERENCES canonical_core.diet_protocols (slug),
	FOREIGN KEY(protocol_b_slug) REFERENCES canonical_core.diet_protocols (slug),
	FOREIGN KEY(winning_protocol_slug) REFERENCES canonical_core.diet_protocols (slug),
	FOREIGN KEY(evidence_artifact_id) REFERENCES canonical_core.evidence_artifacts (id)
)""")
    op.execute("""CREATE TABLE canonical_core.diet_drug_interactions (
	interaction_id UUID DEFAULT gen_random_uuid() NOT NULL,
	protocol_id UUID NOT NULL,
	drug_class_or_name VARCHAR(128) NOT NULL,
	rxnorm_code VARCHAR(32),
	interaction_mechanism VARCHAR(48) NOT NULL,
	rule_payload_jsonb JSONB NOT NULL,
	clinical_severity VARCHAR(16) NOT NULL,
	license_tier VARCHAR(40) NOT NULL,
	evidence_artifact_id UUID NOT NULL,
	PRIMARY KEY (interaction_id),
	CHECK (license_tier IN ('PUBLIC_DOMAIN_US_GOV','PUBLIC_FACTUAL_CLEAN','BRAND_CONTRIBUTED_COMMERCIAL','FIRST_PARTY_CANONICAL')),
	CHECK (clinical_severity in ('CONTRAINDICATED','MAJOR','MODERATE')),
	FOREIGN KEY(protocol_id) REFERENCES canonical_core.diet_protocols (protocol_id),
	FOREIGN KEY(evidence_artifact_id) REFERENCES canonical_core.evidence_artifacts (id)
)""")
    op.execute("""CREATE TABLE canonical_core.diet_ingredient_rules (
	rule_id UUID DEFAULT gen_random_uuid() NOT NULL,
	protocol_id UUID NOT NULL,
	authority_profile_id UUID,
	target_type VARCHAR(32) NOT NULL,
	target_identifier VARCHAR(128) NOT NULL,
	action VARCHAR(24) NOT NULL,
	threshold_jsonb JSONB,
	fail_closed_on_unknown BOOLEAN DEFAULT true NOT NULL,
	severity VARCHAR(16) NOT NULL,
	rationale TEXT NOT NULL,
	license_tier VARCHAR(40) NOT NULL,
	evidence_artifact_id UUID NOT NULL,
	PRIMARY KEY (rule_id),
	CHECK (license_tier IN ('PUBLIC_DOMAIN_US_GOV','PUBLIC_FACTUAL_CLEAN','BRAND_CONTRIBUTED_COMMERCIAL','FIRST_PARTY_CANONICAL')),
	CHECK (target_type in ('FOODON_CLASS','ADDITIVE_FLAG','COMPOUND','ALLERGEN_KAS','ANIMAL_ORIGIN','UPF_TIER','FOOD_GROUP','KEYWORD_TOKEN')),
	CHECK (action in ('EXCLUDE','REQUIRE','LIMIT_SERVING','PAIR_WITH','WARN')),
	CHECK (severity in ('CRITICAL','MAJOR','MODERATE','ADVISORY')),
	FOREIGN KEY(protocol_id) REFERENCES canonical_core.diet_protocols (protocol_id),
	FOREIGN KEY(authority_profile_id) REFERENCES canonical_core.diet_authority_profiles (profile_id),
	FOREIGN KEY(evidence_artifact_id) REFERENCES canonical_core.evidence_artifacts (id)
)""")
    op.execute(
        """CREATE INDEX ix_diet_ingredient_lookup ON canonical_core.diet_ingredient_rules (protocol_id, target_type, target_identifier)"""
    )
    op.execute("""CREATE TABLE canonical_core.diet_nutrient_bounds (
	bound_id UUID DEFAULT gen_random_uuid() NOT NULL,
	protocol_id UUID NOT NULL,
	authority_profile_id UUID NOT NULL,
	nutrient_key VARCHAR(64) NOT NULL,
	scope VARCHAR(24) NOT NULL,
	min_val NUMERIC,
	target_val NUMERIC,
	max_val NUMERIC,
	hard_ceiling NUMERIC,
	hard_floor NUMERIC,
	is_individualized_by_labs BOOLEAN DEFAULT false NOT NULL,
	unit VARCHAR(24) NOT NULL,
	notes TEXT,
	license_tier VARCHAR(40) NOT NULL,
	evidence_artifact_id UUID NOT NULL,
	PRIMARY KEY (bound_id),
	CHECK (license_tier IN ('PUBLIC_DOMAIN_US_GOV','PUBLIC_FACTUAL_CLEAN','BRAND_CONTRIBUTED_COMMERCIAL','FIRST_PARTY_CANONICAL')),
	CHECK (scope in ('PER_DAY','PER_MEAL','PER_100KCAL','PER_KG_RBW','PER_SERVING','DAILY_VARIANCE_PCT')),
	CHECK (greatest(min_val,hard_floor) <= least(max_val,hard_ceiling)),
	FOREIGN KEY(protocol_id) REFERENCES canonical_core.diet_protocols (protocol_id),
	FOREIGN KEY(authority_profile_id) REFERENCES canonical_core.diet_authority_profiles (profile_id),
	FOREIGN KEY(evidence_artifact_id) REFERENCES canonical_core.evidence_artifacts (id)
)""")
    op.execute(
        """CREATE INDEX ix_diet_bound_lookup ON canonical_core.diet_nutrient_bounds (protocol_id, authority_profile_id, nutrient_key, scope)"""
    )
    op.execute("""CREATE TABLE canonical_core.diet_process_rules (
	process_rule_id UUID DEFAULT gen_random_uuid() NOT NULL,
	protocol_id UUID NOT NULL,
	rule_type VARCHAR(32) NOT NULL,
	uo_or_kps_ref VARCHAR(32),
	parameters_jsonb JSONB NOT NULL,
	kitchen_mode VARCHAR(16) DEFAULT 'both' NOT NULL,
	license_tier VARCHAR(40) NOT NULL,
	evidence_artifact_id UUID NOT NULL,
	PRIMARY KEY (process_rule_id),
	CHECK (license_tier IN ('PUBLIC_DOMAIN_US_GOV','PUBLIC_FACTUAL_CLEAN','BRAND_CONTRIBUTED_COMMERCIAL','FIRST_PARTY_CANONICAL')),
	CHECK (rule_type in ('BLOCK_UO','REQUIRE_UO','TEXTURE_IDDSI','TEMP_SERVING','HACCP_LOCK','EQUIPMENT_SEGREGATION','TEMPORAL_WINDOW','GEOMETRY_CHOKING')),
	CHECK (kitchen_mode in ('home','commercial','both')),
	FOREIGN KEY(protocol_id) REFERENCES canonical_core.diet_protocols (protocol_id),
	FOREIGN KEY(evidence_artifact_id) REFERENCES canonical_core.evidence_artifacts (id)
)""")
    op.execute("""CREATE TABLE canonical_core.product_diet_evaluations (
	evaluation_id UUID DEFAULT gen_random_uuid() NOT NULL,
	canonical_product_id UUID NOT NULL,
	formulation_id UUID NOT NULL,
	protocol_id UUID NOT NULL,
	authority_profile_id UUID NOT NULL,
	compatibility_status VARCHAR(24) NOT NULL,
	composite_score NUMERIC(5, 2),
	subscores_jsonb JSONB,
	blocking_reasons_jsonb JSONB DEFAULT '[]' NOT NULL,
	rule_version VARCHAR(24) DEFAULT 'diet_v2.0' NOT NULL,
	evaluated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (evaluation_id),
	CHECK (compatibility_status in ('COMPLIANT','CONDITIONAL','NON_COMPLIANT','UNKNOWN')),
	CHECK (composite_score BETWEEN 0 AND 100),
	UNIQUE (formulation_id, protocol_id, authority_profile_id),
	FOREIGN KEY(canonical_product_id) REFERENCES canonical_core.canonical_products (id),
	FOREIGN KEY(formulation_id) REFERENCES canonical_core.product_formulations (id),
	FOREIGN KEY(protocol_id) REFERENCES canonical_core.diet_protocols (protocol_id),
	FOREIGN KEY(authority_profile_id) REFERENCES canonical_core.diet_authority_profiles (profile_id)
)""")
    op.execute(
        """CREATE INDEX ix_diet_evaluation_filter ON canonical_core.product_diet_evaluations (protocol_id, compatibility_status, composite_score DESC)"""
    )
    op.execute("""CREATE FUNCTION canonical_core.check_diet_evaluation_product() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.canonical_product_id IS DISTINCT FROM (
   SELECT product_id FROM canonical_core.product_formulations WHERE id = NEW.formulation_id
 ) THEN RAISE EXCEPTION 'evaluation product and formulation disagree' USING ERRCODE = '23514';
 END IF;
 RETURN NEW;
END $$""")
    op.execute("""CREATE TRIGGER check_evaluation_product BEFORE INSERT OR UPDATE ON canonical_core.product_diet_evaluations
FOR EACH ROW EXECUTE FUNCTION canonical_core.check_diet_evaluation_product()""")
    op.execute(
        """CREATE INDEX ix_current_diet_glp1 ON canonical_core.product_formulations (((diet_additive_flags_jsonb->>'glp1_compatibility_score')::numeric)) WHERE is_current = true"""
    )
    op.execute(
        """CREATE INDEX ix_current_diet_kcl ON canonical_core.product_formulations (((diet_additive_flags_jsonb->>'has_kcl_salt_substitute')::boolean)) WHERE is_current = true"""
    )
    op.execute(
        """CREATE INDEX ix_current_diet_phosphate ON canonical_core.product_formulations (((diet_additive_flags_jsonb->>'has_inorganic_phosphate_additive')::boolean)) WHERE is_current = true"""
    )


def downgrade() -> None:
    op.execute("""DROP TABLE canonical_core.product_diet_evaluations""")
    op.execute("""DROP TABLE canonical_core.diet_process_rules""")
    op.execute("""DROP TABLE canonical_core.diet_nutrient_bounds""")
    op.execute("""DROP TABLE canonical_core.diet_ingredient_rules""")
    op.execute("""DROP TABLE canonical_core.diet_drug_interactions""")
    op.execute("""DROP TABLE canonical_core.diet_conflict_resolutions""")
    op.execute("""DROP TABLE canonical_core.diet_protocols""")
    op.execute("""DROP TABLE canonical_core.diet_authority_profiles""")
    op.execute("""DROP FUNCTION canonical_core.check_diet_evaluation_product()""")
    op.execute("""CREATE OR REPLACE FUNCTION canonical_core.guard_version() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            IF NEW IS NOT DISTINCT FROM OLD THEN RETURN NEW; END IF;
            IF NOT OLD.is_current OR NEW.is_current OR
                (to_jsonb(OLD) - 'is_current' - 'effective_to') IS DISTINCT FROM
                (to_jsonb(NEW) - 'is_current' - 'effective_to') THEN
                RAISE EXCEPTION 'insert a new formulation version' USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END $$""")
    op.execute(
        """ALTER TABLE canonical_core.product_formulations DROP COLUMN diet_additive_flags_jsonb"""
    )
    op.execute("""ALTER TABLE canonical_core.ingredient_nodes DROP COLUMN diet_compounds_jsonb""")
