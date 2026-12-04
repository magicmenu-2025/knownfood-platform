# Stack 3 · Public review candidate

Edition review-23f51229. Source SHA-256: 23f5122953b096390c7349e14c6861f6877a9e953384f12445c4108098b22490.

Review limits, references and qualifications in this publication are unverified.

# WP-1 · Architecture and numbering

The numbering allocations are examples within this candidate edition. The same ID may describe different foods in another stack.

## 1.1 Complete Aerospace-to-Food Engineering Crosswalk

Aviation scaled globally because engineering drawings decouple design intent from individual suppliers through statistically bounded material allowables (**MMPDS**), vendor-neutral hardware specifications (**SAE AMS / NASM**), deterministic manufacturing operations (**Boeing BAC**), and independent special-process accreditation (**PRI NADCAP**). The Knowing Food Foundation (`KnownFood.org`) applies this exact architecture to food, establishing an auditable, fail-closed engineering layer above US FDA and Codex baselines.

| Knowing Food Code | Document Class | Aerospace Analog | Existing Public-Domain / Statutory Baseline (`KF-S`) | Knowing Food Engineering Extension (`KF-B` / `KF-A`) |
| :--- | :--- | :--- | :--- | :--- |
| **`KFS-XXXX`** | Food Specification (Material Level) | SAE AMS / Boeing BMS | FDA 21 CFR Parts 130–169 Standards of Identity; USDA AMS CIDs; USDA IMPS/NAMP | Parametric culinary physics (rheology, water activity, ash, moisture), mycotoxin/pathogen ceilings, UPF marker rules, FSMA 204 tagging, and `KAS` allergen bindings |
| **`KFS-XXXX-YYYY`** | Standard Item (Configuration) | NAS / NASM / BACB Dash Callout | USDA FBG / CN packs; 9 CFR 381 retained-water declarations | Locks exact cut/portion weight, pack hierarchy, retained water/solution %, enrichment, thermal kill-step, `KAS` Allergen Class (`0`–`3`), and normalized `$/usable lb` comparability |
| **`KPS-XXX`** | Process Specification | Boeing BAC 5000–5900 Series | FDA Food Code 2026; 21 CFR Part 117 FSMA; Codex CXC 80-2020 | Deterministic 6-block transformation operator for computable recipe DAGs with thermal/shear tolerances, allergen epitope flags, moisture yield transforms, and hard `KTM` verification gates |
| **`KTM-XXX`** | Test Method | ASTM / AOAC / SAE NDT | AOAC OMA Appendix M; FDA BAM; AACCI Approved Methods; IDDSI Framework | Matrix-specific extraction & recovery rules, dual-method ELISA/LC-MS/MS confirmation, heterogeneous particulate sampling, and mandatory ELISA kit-bridging protocols |
| **`KAS-XXX`** | Allergen Specification | Safety-Critical Design Spec (SAE AS / FAR 25) | FALCPA / FASTER Act (Big 9); 21 CFR 101.91 (<20 ppm gluten); Codex CXS 1-1985 (2026 PAL RfDs) | Quantitative Action Levels for Big 9 + Codex/EU 14+, Tier 1 ED01 clinical floor, symmetric prohibition of unsubstantiated PAL, and fail-closed 6-state `AllergenState` enum |
| **`KKQ-XXX`** | Kitchen / Plant Qualification | Boeing D1-4426 / PRI NADCAP | FDA facility registration; local health department inspection | 1:1 special-process accreditation paired directly to `KPS-XXX` (e.g., `KPS-410` ↔ `KKQ-410`), requiring calibrated instrumentation, hygienic zoning, and annual re-audits |
| **`KHB`** | Handbook | MMPDS (formerly MIL-HDBK-5) | USDA FDC; Nutrient Retention R6; Cooking Yields R2; Ag Handbook 102; FoodKeeper | Statistically derived $P_{99}/C_{95}$ (`KF-A`) and $P_{90}/C_{95}$ (`KF-B`) allowables, left-censored analytical math, culinary physics curves, and DAG propagation equations |
| **`KQP`** | Qualified Products List | QPL | USDA FDC Branded Foods; SmartLabel; GS1 GDSN | Registry of commercial SKUs verified via `KFA` and continuous surveillance to conform to a specific `KFS-XXXX-YYYY` configuration, with automatic recall/drift suspension |
| **`KQM`** | Qualified Manufacturers List | QML | FDA Food Facility Registry; USDA FSIS MPI Directory | Registry of mills, processors, co-packers, and commercial/clinical kitchens holding active `KKQ-XXX` accreditations |
| **`KQD`** | Shared Qualification Dataset | MMPDS Statistical Data Package | Single-lot supplier Certificates of Analysis (CoAs) | Pooled, anonymized, multi-lot/multi-harvest ISO 17025 analytical datasets substantiating industry-wide `KF-A`/`KF-B` material and allergen allowables |
| **`KCC`** | Certificate of Conformance & Lot Analysis | CoC / Certified Material Test Report | Paper/PDF supplier CoA | Machine-readable JSON-LD eCoA bound to GS1 Digital Link (`.../01/{gtin}/10/{lot}`), SHA-256 `evidence_artifacts`, and `license_tier` provenance |
| **`KFA`** | First Article Report | AS9102 First Article Inspection (FAI) | Informal supplier onboarding questionnaire | Mandatory 3-form initial batch/line qualification package (Part, Material/Process, Characteristic Accountability) required before `KQP`/`KQM` release |
| **`KNC`** | Nonconformance Report | Aerospace NCR / MRB | Internal QA hold log | Formal quarantine, root-cause/CAPA, MRB disposition (prohibiting "Use-As-Is" overrides of `KAS` ceilings), and automated downstream recipe-graph pedigree downgrade |
| **`KRS-XXX`** | Recipe Specification (Computable DAG) | Engineering Drawing / Bill of Process | Static text recipes (DoD AFRS, USDA CNRB, MyPlate) | Executable Directed Acyclic Graph assembling `KFS-XXXX-YYYY` input nodes via `KPS-XXX` edges with deterministic retention, AP→EP yield, moisture-concentration allergen math, and clinical variant branching |

## 1.2 Master Numbering Allocation Registry & Configuration Control

### A. Food Material Specifications (`KFS-0000` – `KFS-9999`)

| Block | Category Domain | Example Material IDs | Primary Public-Domain Anchor |
| :--- | :--- | :--- | :--- |
| **`KFS-0000`–`0999`** | Meta-Standards, Water, Ice & Culinary Salt Systems | `KFS-0100` Potable Process Water; `KFS-0200` Non-Iodized Kosher Salt | EPA SDWA; 21 CFR 100.155; Codex CXS 150 |
| **`KFS-1000`–`1999`** | Grains, Flours, Starches, Pasta & Bakery Bases | `KFS-1100` Wheat Flour, HRW, Bread Grade; `KFS-1200` Rolled Oats (GF) | 21 CFR Part 137 & 139; USDA AMS Grain CIDs |
| **`KFS-2000`–`2999`** | Produce (Fresh, Frozen, Canned, Dried) & Fruit Products | `KFS-2100` Tomatoes, Canned, Diced; `KFS-2200` Spinach, IQF Chopped | 21 CFR Parts 145–155; USDA AMS Produce Grades/CIDs |
| **`KFS-3000`–`3999`** | Poultry, Red Meat, Pork & Seafood Proteins | `KFS-3100` Chicken Breast, Boneless/Skinless; `KFS-3200` Ground Beef 80/20 | USDA IMPS/NAMP Series 100–800; 9 CFR Part 381/319 |
| **`KFS-4000`–`4999`** | Dairy, Eggs & Plant-Based Dairy Analogs | `KFS-4100` Butter, Unsalted Grade AA; `KFS-4200` Liquid Whole Egg, Pasteurized | 21 CFR Parts 131–133, 160; USDA AMS Dairy/Egg Grades |
| **`KFS-5000`–`5999`** | Edible Oils, Fats, Shortenings & Emulsified Dressings | `KFS-5100` High-Oleic Sunflower Frying Oil; `KFS-5500` Buttermilk Ranch Dressing | 21 CFR Part 169; Codex CXS 210; USDA Oil CIDs |
| **`KFS-6000`–`6999`** | Legumes, Nuts, Seeds, Soy & Alternative Proteins | `KFS-6100` Black Beans, Canned Low-Sodium; `KFS-6300` SunButter / Seed Spreads | USDA AMS Bean/Nut CIDs; Codex CXS 171 |
| **`KFS-7000`–`7999`** | Sauces, Stocks, Condiments, Spices & Culinary Intermediates | `KFS-7100` Chicken Stock, Low-Sodium; `KFS-7400` Tomato Paste, 26% NTSS | 21 CFR Part 155; USDA AMS Sauce/Spice CIDs |
| **`KFS-8000`–`8999`** | Beverages, Clinical Nutrition & Dysphagia Thickened Liquids | `KFS-8100` Apple Juice 100%; `KFS-8500` IDDSI Level 2 Mildly Thick Water | 21 CFR Part 146; IDDSI Standards |
| **`KFS-9000`–`9999`** | Functional Additives, Leaveners, Hydrocolloids & Thickeners | `KFS-9100` Baking Powder, Aluminum-Free; `KFS-9300` Xanthan Gum (Dysphagia Grade) | 21 CFR Parts 172–184; FCC (Food Chemicals Codex) |

**Dash Configuration (`-YYYY`), Revision & Obsolescence Rules:**
1. **Standard Item Dash Allocation (`-0001` through `-9999`):** Every orderable configuration locks exact cut/portion size, pack format, retained water/solution %, enrichment, thermal kill-step, and `KAS-000` Allergen Control Class. Dash numbers are immutable once published; if physical or safety bounds change materially, a **new dash number** is assigned rather than mutating an existing `-YYYY`.
2. **Revision Control (`Rev A`, `Rev B`, ...):** Initial baseline releases carry `Rev A` (Drafts carry `Rev -` or `Draft A`). Substantive technical revisions increment the letter (`Rev B`, omitting `I`, `O`, `Q`, `S`, `X`, `Z` per ASME Y14.35 / aerospace convention). Editorial errata append numeric sub-revisions (`Rev A.1`).
3. **Supersession & Non-Delete Discipline:** Obsolete specs are transitioned to `SUPERSEDED_BY` or `CANCELLED_INACTIVE` with mandatory pointer metadata; records are never hard-deleted, preserving historical `KRS` and `KCC` auditability.

### B. Process (`KPS-XXX` ↔ `KKQ-XXX`), Test (`KTM-XXX`), and Allergen (`KAS-XXX`) Numbering

| Family | Reserved Blocks | Domain Coverage & Pairing Rule |
| :--- | :--- | :--- |
| **`KPS-001`–`099`** | Receiving, Storage, Tempering & Cold-Chain Control | `KPS-010` Cold-Chain Receiving; `KPS-020` Controlled Thawing (FDA Food Code 2026) |
| **`KPS-100`–`199`** | Moist-Heat & Dry-Heat Thermal Transformations | `KPS-110` Poach/Braise; `KPS-120` Simmer/Reduction; `KPS-140` Convection Roasting |
| **`KPS-200`–`299`** | Mechanical, Milling, Emulsification & Structural Ops | `KPS-210` Roller Milling; `KPS-230` High-Shear Emulsification; `KPS-250` Lamination |
| **`KPS-300`–`399`** | Chemical, Biochemical, Fermentation & Curing Ops | `KPS-310` Yeast Fermentation; `KPS-320` Enzymatic Hydrolysis; `KPS-330` Acidification |
| **`KPS-400`–`499`** | High-Risk Thermal, Frying, Retort & Kill-Step Ops | **`KPS-410`** Deep-Fry, Dedicated Oil (↔ **`KKQ-410`**); `KPS-420` Flour Heat Treatment (↔ `KKQ-420`) |
| **`KPS-500`–`599`** | Allergen Control, Sanitation & Line Clearance | **`KPS-501`** Allergen Changeover & Line Clearance (↔ **`KKQ-501`**); `KPS-510` Dedicated Facility Zoning (↔ `KKQ-510`) |
| **`KPS-600`–`699`** | Clinical Texture Modification (IDDSI 0–7) & Holding | **`KPS-620`** Purée to IDDSI Level 4 (↔ **`KKQ-620`**); `KPS-630` Two-Stage Blast Cooling (↔ `KKQ-630`) |
| **`KPS-700`–`999`** | Packaging, MAP/Vacuum, Labeling & Digital Serialization | `KPS-710` GS1 Digital Link Lot Coding; `KPS-720` Metal Detection & X-Ray Control |
| **`KKQ-XXX`** | **Strict 1:1 Pairing Rule:** Every Special Process `KPS-XXX` pairs directly to `KKQ-XXX` (e.g., `KPS-410` ↔ `KKQ-410`; `KPS-501` ↔ `KKQ-501`; `KPS-620` ↔ `KKQ-620`). Dedicated mill/facility base qualifications occupy `KKQ-100`–`199` (e.g., `KKQ-110` Dedicated Allergen-Free Grain Mill). | |
| **`KTM-100`–`199`** | Physical, Rheological, Sensory & IDDSI Texture Testing | `KTM-110` Drained Weight; `KTM-140` Frying Oil TPM/FFA; `KTM-160` IDDSI Level 4 Battery |
| **`KTM-200`–`299`** | Compositional, Nutritional & Atwater Verification | `KTM-210` Moisture/Protein/Ash; `KTM-220` Added Water/Solution %; `KTM-230` Atwater Audit |
| **`KTM-300`–`399`** | Microbiological Pathogens & Mycotoxins | `KTM-310` *Salmonella*/STEC Screen; `KTM-320` DON & Ochratoxin A; `KTM-330` Howard Mold |
| **`KTM-400`–`499`** | Chemical Contaminants, Heavy Metals & Adulteration | `KTM-410` Heavy Metals (ICP-MS); `KTM-420` Peroxide Value & Acrylamide; `KTM-430` BPA-NI Screening |
| **`KTM-700`–`799`** | Allergen Immunoassay, Proteomics, PCR & Sampling | **`KTM-700`** Peanut ELISA; **`KTM-701`** Multi-Allergen LC-MS/MS; **`KTM-710`** Swab/Rinse; **`KTM-720`** Particulate Sampling; **`KTM-730`** Kit Bridging & Ring Trial |
| **`KTM-800`–`899`** | Statistical Qualification & `KQD` Data Analysis Protocols | `KTM-810` Censored MLE/Kaplan-Meier; `KTM-820` MMPDS Parametric/Non-Parametric Tolerance Limits |
| **`KAS-000`–`099`** | Allergen Specifications (`KAS-000` Master Framework; `KAS-001`–`009` US Big 9; `KAS-010` Celiac Gluten; `KAS-011`–`015` Codex/EU Extended; `KAS-016` Clinical Watchlist) | |

## 1.3 Public-Domain "Wrap & Extend" Architecture & Clean-Room Firewall

All `KF-S` baseline requirements are seeded exclusively from `PUBLIC_DOMAIN_US_GOV` (17 U.S.C. § 105 / CC0) and `PUBLIC_FACTUAL_CLEAN` sources. Viral share-alike datasets (Open Food Facts ODbL 1.0, Wikibooks CC-BY-SA) and proprietary distributor portals/invoices (Sysco/US Foods gated dumps) are strictly firewalled out of `canonical_core`, `KQD`, `KQP`, and all `KFS`/`KAS` allowables.

| Public-Domain Source | License Tier | Mapped `KF-S` Baseline Role | Knowing Food Extension (`KF-B` / `KF-A`) |
| :--- | :--- | :--- | :--- |
| **FDA 21 CFR Parts 101, 117, 130–169** | `PUBLIC_DOMAIN_US_GOV` | Legal Standards of Identity, gluten-free (<20 ppm), Big 9 labeling, FSMA Preventive Controls | Adds parametric functional tolerances, quantitative Big 9 cross-contact limits, and symmetric PAL prohibition |
| **USDA AMS Commercial Item Descriptions (CIDs) & Grade Standards** | `PUBLIC_DOMAIN_US_GOV` | Institutional procurement specs for produce, canned goods, grains, dairy, oils, poultry | Wraps CID prose into JSON-LD `KFS-XXXX-YYYY` schemas with `$/drained lb` and `$/usable lb` yield normalizers |
| **USDA IMPS / NAMP Meat & Poultry Specs & 9 CFR 319/381** | `PUBLIC_DOMAIN_US_GOV` | Cut geometry, trim standards, retained-water & solution labeling disclosures | Adds `-0001` (0% solution) vs. `-0002` (≤15% solution) protein-yield economics and lot `KCC` pathogen gates |
| **USDA FDC, FBG, Ag HB 102, Nutrient Retention R6, Cooking Yields R2, FoodKeeper** | `PUBLIC_DOMAIN_US_GOV` | Generic nutrient profiles, AP→EP yields, cooking moisture/fat changes, True Retention ($\text{TR}\%$), shelf-life timelines | Feeds deterministic `KRS` DAG compilation, Atwater >20% divergence holds, and dual-mode Home/Commercial safety engines |
| **FDA Food Code 2026 & USDA FSIS Consumer Guidance** | `PUBLIC_DOMAIN_US_GOV` | Commercial/clinical CCPs (41°F–135°F, 2-stage cooling) vs. Home CCPs (40°F–140°F) | Enforces mode-specific `KPS` thermal gates and `KKQ` kitchen qualification checklists |
| **Codex Alimentarius CXS 1-1985 (2026 PAL Annex) & CXC 80-2020** | `PUBLIC_FACTUAL_CLEAN` | International ED05 Reference Doses & allergen hygiene principles | Closes Codex's asymmetric PAL loophole and adds Tier 1 ED01 clinical floors (`KF-A`) |
| **FoodOn Ontology, GS1 Digital Link & 3-A / EHEDG** | `PUBLIC_FACTUAL_CLEAN` | Semantic food URIs, `.../01/{gtin}/10/{lot}` resolution, hygienic stainless geometry ($R_a \le 0.8\,\mu\text{m}$) | Binds live lot eCoAs (`KCC`) and equipment calibration (`KKQ`) directly to recipe DAGs |

# WP-2 · Evidence and statistical methods

Statistical bases, sample sizes and equations are proposals. The source supplies no independently audited qualification dataset for these values.

## 2.1 Four-Tier Pedigree Basis (KF-A, KF-B, KF-S, KF-U)

Modeled directly on **MMPDS (MIL-HDBK-5) Chapter 9**, `KHB` replaces unverified averages and single-lot supplier CoAs with statistically derived tolerance bounds. For safety-critical upper ceilings (allergen concentration, mycotoxins, heavy metals), the allowable is an **upper one-sided tolerance limit ($U_{P,C}$)** guaranteeing that at least proportion $P$ of the population lies at or below the ceiling with confidence $C$. For functional/nutritional minimums (protein %, drained weight), a **lower one-sided tolerance limit ($L_{P,C}$)** or two-sided tolerance interval applies.

| Pedigree Basis | Statistical Definition | Minimum Qualification Sample Matrix (`KQD`) | Lab & Facility Gate | Recipe Graph (`KRS`) Eligibility |
| :--- | :--- | :--- | :--- | :--- |
| **`KF-A` Basis** *(Clinical / Safety-Critical)* | **$P_{99}/C_{95}$**: $\ge 99\%$ of population conforms at $95\%$ confidence | **$n \ge 100$** analytical sub-samples across **$\ge 10$ independent lots**, **$\ge 2$ production lines/mills** (for industry-wide pooled `KQD`, or $\ge 1$ dedicated line for plant-specific `KQD`), and **$\ge 3$ agricultural harvests/seasons** (or $n \ge 299$ if non-parametric) | ISO/IEC 17025 accredited labs; dual-method verification (`KTM-700` + `KTM-701` or second antibody); active `KQM` (`KKQ` Class 1) | Permitted for all `KRS`, including Pediatric, Clinical, and Zero-PAL Class 1 menus |
| **`KF-B` Basis** *(Commercial High-Reliability)* | **$P_{90}/C_{95}$**: $\ge 90\%$ of population conforms at $95\%$ confidence | **$n \ge 30$** analytical sub-samples across **$\ge 5$ independent lots** and **$\ge 2$ production shifts/runs** (or $n \ge 29$ if non-parametric) | ISO/IEC 17025 lab; AOAC OMA Appendix M single-method + annual confirmatory audit; validated `KPS-501` (`KKQ-501`) | Permitted for Commercial Class 2 `KRS`; blocks Class 1 clinical release |
| **`KF-S` Basis** *(Public Statutory Baseline)* | Statutory regulatory minimum only (no empirical cross-contact confidence bound) | Crosswalk to FDA 21 CFR / USDA AMS CID / USDA IMPS + standard supplier CoA | Standard FDA/USDA facility registration | Permitted for non-allergen-certified institutional/home `KRS`; `AllergenState` cannot exceed `NOT_INTENTIONALLY_INCLUDED` unless independently verified |
| **`KF-U` Basis** *(Unverified / Empirical)* | No statistical guarantee | Single-lot test, unverified label text, or R&D trial | None | **Strictly prohibited** from compiling into certified production `KRS` graphs |

### Parametric vs. Non-Parametric Decision Tree & Left-Censored Analytical Math (`KTM-810` / `KTM-820`)

1. **Handling Left-Censored Analytical Data ($<\text{LOQ}$ / Non-Detects):**
   Naive substitution of non-detects with $0$ or $\text{LOQ}/2$ biases variance estimates and invalidates $P_{99}/C_{95}$ bounds. `KHB` mandates:
   - **Censoring $< 15\%$:** Compute log-normal Maximum Likelihood Estimation (**MLE / Tobit**) treating observations below $\text{LOQ}$ as interval-censored in $(0, \text{LOQ}]$ via the likelihood function:
     $$\mathcal{L}(\mu, \sigma) = \prod_{i \in \text{det}} \frac{1}{x_i \sigma \sqrt{2\pi}} \exp\left(-\frac{(\ln x_i - \mu)^2}{2\sigma^2}\right) \cdot \prod_{j \in \text{ND}} \Phi\left(\frac{\ln(\text{LOQ}_j) - \mu}{\sigma}\right)$$
   - **Censoring $15\%\text{ – }80\%$:** Use **Regression on Order Statistics (ROS)** or **Kaplan-Meier** survival-function estimation (reversed scale) with bootstrap $95\%$ confidence intervals for the $99\text{th}$ or $90\text{th}$ percentile.
   - **Censoring $> 80\%$ (Typical for Dedicated Class 1 Lines):** Parametric normality cannot be assumed. Qualification requires **exact binomial/non-parametric order-statistic bounds**: to verify that at least proportion $P$ of the population is $<\text{LOQ}$ with confidence $C$ given $k = 0$ detections in $n$ independent samples:
     $$1 - P^n \ge C \implies n \ge \frac{\ln(1 - C)}{\ln(P)}$$
     - **Checkable Math (`KF-A` non-parametric zero-detect):** $n \ge \frac{\ln(1 - 0.95)}{\ln(0.99)} = \frac{-2.99573}{-0.0100503} = 298.07 \implies \mathbf{n \ge 299}$ consecutive non-detect sub-samples (or $n \ge 100$ coupled with mandatory Class 1 dedicated-facility engineering controls under `KKQ-510` providing structural prior probability).
     - **Checkable Math (`KF-B` non-parametric zero-detect):** $n \ge \frac{\ln(1 - 0.95)}{\ln(0.90)} = \frac{-2.99573}{-0.1053605} = 28.43 \implies \mathbf{n \ge 29}$ independent non-detect sub-samples (rounded to $n \ge 30$).

2. **MMPDS Chapter 9 Distribution Selection Decision Tree (for Continuous Uncensored / Weakly Censored Data):**
   - **Step 1 — Anderson-Darling Goodness-of-Fit (ADK) Test ($\alpha = 0.05$):** Test log-transformed data $y_i = \ln(x_i)$ against **Log-Normal**, **3-Parameter Weibull**, and **Normal** (for physical specs like protein % or moisture %).
   - **Step 2 — Parametric Tolerance Limit (if ADK passes):**
     - *Log-Normal Upper Bound:* $U_{P,C} = \exp\left(\bar{y} + k_1(n, P, C) \cdot s_y\right)$, where $k_1$ is the exact one-sided noncentral-$t$ tolerance factor:
       - At $n = 100$: $k_1(100, 0.99, 0.95) = \mathbf{2.684}$.
       - At $n = 30$: $k_1(30, 0.90, 0.95) = \mathbf{1.778}$.
     - *Worked Checkable Example (Log-Normal Peanut Trace in Shared-Line Oats, $n=30$, `KF-B`):* Suppose $\bar{y} = \ln(2.2\text{ ppm}) = 0.7885$ and $s_y = 0.650$. Then:
       $$U_{90,95} = \exp(0.7885 + 1.778 \times 0.650) = \exp(0.7885 + 1.1557) = \exp(1.9442) = \mathbf{6.99\text{ ppm}}$$
       At $M_s = 0.050\text{ kg}$ (50 g serving), $6.99\text{ ppm} < 40.0\text{ ppm}$ (`KAS-001` Tier 2 Action Level) $\implies$ **PASS `KF-B`**.
   - **Step 3 — Non-Parametric Fallback (if all parametric fits fail ADK):** Rank observations $X_{(1)} \le X_{(2)} \le \dots \le X_{(n)}$ and select order statistic $X_{(r)}$ where cumulative binomial probability $\sum_{j=r}^{n} \binom{n}{j} P^j (1-P)^{n-j} \le 1 - C$ (requiring $n \ge 299$ for `KF-A` maximum $r=n$, and $n \ge 29$ for `KF-B` maximum $r=n$).

## 2.2 Heterogeneous Particulate vs. Homogeneous Matrix Statistics

Food cross-contact falls into two physically distinct statistical regimes:

| Regime | Physical Examples | Sampling Distribution | Required Sampling Strategy (`KTM-720`) |
| :--- | :--- | :--- | :--- |
| **Homogeneous Matrix** | Milk powder in chocolate; soy flour in wheat flour; liquid egg in batter; refined oil transfer | Continuous Log-Normal / Normal | Stratified composite across start, middle, end of lot ($n \ge 5$–$10$ increments homogenized to $\ge 500\text{ g}$ lab sample) |
| **Heterogeneous Particulate** | Peanut fragments in oats/flour; sesame seeds in spices; tree nut slivers in granola | **Poisson / Hypergeometric** discrete particle arrival | Incremental Sampling Methodology (ISM): **$\ge 30$ spatial increments** across lot geometry, combined to mass $M_{\text{comp}}$ calculated to guarantee $\ge 95\%$ detection probability, milled entirely to $< 500\,\mu\text{m}$ prior to sub-sampling |

**Particulate Detection Math:** For a lot with mean defect density $\lambda$ allergenic particles per kg and total composite sample mass $M_{\text{comp}}$ (kg), the probability of capturing at least one allergenic particle is:
$$P(\text{detect} \ge 1) = 1 - e^{-\lambda M_{\text{comp}}}$$
For a $95\%$ detection probability ($P \ge 0.95$) against a contamination rate of $\lambda = 1$ peanut fragment (e.g., 20 mg fragment containing 5 mg protein—exceeding both Tier 1 and Tier 2 RfDs in a single bite) per 2.0 kg ($\lambda = 0.5\text{ particles/kg}$):
$$M_{\text{comp}} \ge \frac{-\ln(1 - 0.95)}{0.5} = \frac{2.9957}{0.5} = \mathbf{5.99\text{ kg}} \approx \mathbf{6.0\text{ kg}}$$
Thus, `KTM-720` prohibits single 50 g grab samples for dry particulate allergen verification and mandates full-composite milling of multi-kilogram ISM samples.

## 2.3 KQD Pooling, Outlier Screening & Recertification Rules

1. **Multi-Manufacturer `KQD` Pooling (MMPDS $k$-Sample Anderson-Darling Test):** Multiple `KQM`-accredited facilities producing the exact same `KFS-XXXX-YYYY` may pool anonymized lot telemetry into a shared industry `KQD` only if the $k$-sample Anderson-Darling test ($ADK$) confirms statistical homogeneity across manufacturers ($\text{ADK} \le \text{ADK}_{\text{crit}}$ at $\alpha = 0.025$). If a manufacturer exhibits significantly higher variance or shift, it is excluded from the pooled `KQD` and must qualify on a plant-specific `KQD`.
2. **Outlier Screening (No Silent Deletion):** Maximum Normed Residual (MNR) screening flags statistical outliers. Safety-critical high-side outliers (e.g., an allergen spike) **may never be discarded** unless a documented `KNC` laboratory error investigation proves lab contamination via retained split-sample re-analysis under `KTM-701`.
3. **Annual Surveillance Drift Checks & Automatic Downgrade Triggers:**
   - Every active `KQD` ingests continuous lot `KCC` telemetry. A quarterly **CUSUM (Cumulative Sum)** and **EWMA** control chart tests whether rolling lot variance $\hat{\sigma}^2$ or upper tolerance limit $U_{P,C}$ breaches the specification ceiling.
   - **Automatic Downgrade Trigger:** If any single rolling $12$-month surveillance batch exceeds $U_{P,C}$ without an approved `KNC` laboratory-error root cause, or if annual surveillance sample counts drop below $n=12$/year (`KF-A`) or $n=6$/year (`KF-B`), the `KQD` automatically downgrades (`KF-A` $\rightarrow$ `KF-B` $\rightarrow$ `KF-S`), cascading immediately to the `KQP` and subscribing `KRS` recipe graphs.

## 2.4 Computable Recipe Graph (KRS) Propagation Engine Math

Every `KRS-XXX` is a Directed Acyclic Graph $G = (V, E)$ where input vertices $v \in V_{\text{in}}$ bind to `KFS-XXXX-YYYY` configurations and transformation vertices $u \in V_{\text{proc}}$ execute `KPS-XXX` operators.

### 1. Weakest-Link Pedigree & Six-State `AllergenState` Propagation
Define the strict pedigree total order: $\text{KF-U} < \text{KF-S} < \text{KF-B} < \text{KF-A}$. For any output node $w$ with upstream dependency closure $\mathcal{D}(w)$ (all ancestor input materials and process steps):
$$\text{Pedigree}(w) = \min_{x \in \mathcal{D}(w)} \text{Pedigree}(x)$$
Define the fail-closed six-state allergen severity lattice (strictly for each analyte $a \in \text{KAS-001}\dots\text{015}$):
$$\text{VERIFIED\_FREE\_FROM} \prec \text{NOT\_INTENTIONALLY\_INCLUDED} \prec \text{UNKNOWN} \prec \text{MAY\_CONTAIN\_SHARED\_FACILITY} \prec \text{MAY\_CONTAIN\_SHARED\_EQUIPMENT} \prec \text{CONTAINS}$$
$$\text{AllergenState}(w, a) = \max_{x \in \mathcal{D}(w)} \text{AllergenState}(x, a)$$
*Fail-Closed Rule:* If any shared-equipment `KPS` node lacks an active `KCC` clearance token under `KPS-501`, that edge injects $\text{MAY\_CONTAIN\_SHARED\_EQUIPMENT}$ for the outgoing allergen $a$, overriding all `VERIFIED_FREE_FROM` inputs.

### 2. Moisture / Mass-Loss Concentration & Serving-Size Re-Evaluation
When a thermal or dehydration `KPS` edge alters batch mass by yield factor $Y_m = M_{\text{out}} / M_{\text{in}}$ (where $Y_m < 1.0$ denotes evaporation/reduction and $Y_m > 1.0$ denotes hydration):
$$\text{ppm}_{\text{out}, a} = \frac{\text{ppm}_{\text{in}, a}}{Y_m}$$
For a multi-ingredient assembly yielding finished batch mass $M_{\text{batch}}$ (kg) and finished Reference Serving Size $M_s$ (kg), the total upper-bound allergenic protein dose per serving $D_s(a)$ (mg) is:
$$D_s(a) = \left(\frac{M_s}{M_{\text{batch}}}\right) \sum_{i \in V_{\text{in}}} M_{i,\text{in}} \cdot C_{i,a}$$
where $M_{i,\text{in}}$ is input mass (kg) and $C_{i,a}$ is the `KQD` upper tolerance limit ($\text{mg/kg} = \text{ppm}$) of allergen $a$ in ingredient $i$. Certification passes if and only if $D_s(a) \le \text{RfD}_{\text{Tier}}(a)$ AND every constituent holds `VERIFIED_FREE_FROM`.

### 3. Epitope Modification & Protein Denaturation Flags
Any `KPS` node applying dry heat $> 130^\circ\text{C}$ ($266^\circ\text{F}$; roasting, baking, deep-frying), fermentation ($\text{pH} < 4.6$ with proteolysis), or enzymatic hydrolysis sets `epitope_altered = TRUE` on output edges for heat-labile/proteolyzed analytes (Peanut Ara h 1/3, Egg ovalbumin, Milk $\beta$-lactoglobulin, Gluten prolamins). The `KRS` compiler then prohibits standard sandwich ELISA as a sole verification gate and mandates competitive ELISA (e.g., R5 Mendez competitive for fermented gluten) or **`KTM-701` LC-MS/MS** confirmatory proteomics.

### 4. USDA True Retention ($\text{TR}\%$), AP→EP Yield & Atwater Sanity Gate
For each nutrient $k$ across a cooking `KPS` node, retained cooked nutrient mass uses the USDA Nutrient Retention Release 6 True Retention equation:
$$\text{TR}_k\% = \frac{N_{c,k} \cdot G_c}{N_{r,k} \cdot G_r} \times 100 \implies N_{\text{cooked}, k} = \left(\sum_i M_{i,\text{EP}} \cdot n_{i,k}\right) \cdot \frac{\text{TR}_k\%}{100}$$
where $M_{i,\text{EP}} = M_{i,\text{AP}} \cdot Y_{\text{trim}, i}$. Every compiled `KRS` and incoming `KCC` nutrition payload executes the deterministic **Atwater Calorie Sanity Gate**:
$$E_{\text{Atwater}} = 4 \cdot P(\text{g}) + 4 \cdot C(\text{g}) + 9 \cdot F(\text{g}) \quad (\text{or } 4\cdot\text{NetCarb} + 2\cdot\text{Fiber where declared})$$
$$\Delta_{\text{Atwater}} = \frac{\left|E_{\text{declared}} - E_{\text{Atwater}}\right|}{E_{\text{Atwater}}} \times 100\%$$
If $\Delta_{\text{Atwater}} > 20.0\%$, the compiler sets `anomaly_flags = ["ATWATER_DIVERGENCE_GT_20PCT"]`, blocks automatic `KQP`/`KCC` acceptance, and opens a `KNC` review record.

# WP-3 · Allergen specifications

Clinical thresholds and allergen classes are unverified proposals. They cannot establish that a food or serving is safe for a particular person.

## 3.1 Full Baseline Document: KAS-000 Rev A

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KAS-000`** | **Rev A** | Candidate baseline | Clinical & Patient Safety Steering Group *(Veto Authority)* | `KAS-001`–`016`, `KPS-501`, `KTM-700`–`730`, `KHB`, `KQD` | SAE AS Safety-Critical Design Spec / MMPDS Allowables | `canonical_core.allergen_assessments` |

### 1. SCOPE
1.1 **Purpose:** Establishes the master quantitative allergen control architecture, fail-closed six-state taxonomy, Allergen Control Classes (`Class 0`–`3`), dynamic Action Level math, symmetric Precautionary Allergen Labelling (PAL) prohibition, statistical qualification (`KQD`), clean-room data-rights firewall, and nonconformance triggers governing all Knowing Food specifications (`KFS`, `KPS`, `KRS`, `KTM`, `KKQ`, `KCC`, `KQP`, `KQM`).
1.2 **Statutory Baseline vs. Knowing Food Extension:**
- *Statutory Baseline (`KF-S`):* US FALCPA (2004), FASTER Act (2021) Big 9 intentional-ingredient labeling, FDA 21 CFR 101.91 (<20 ppm gluten), and Codex CXS 1-1985 (2026 PAL Annex ED05 Reference Doses).
- *Knowing Food Engineering Extension (`KF-B`/`KF-A`):* Establishes legally enforceable quantitative cross-contact Action Levels for all Big 9 + Codex/EU 14+ allergens, introduces a strict **Tier 1 Clinical Floor (ED01)**, eliminates Codex's asymmetric PAL over-labeling loophole, enforces $P_{99}/C_{95}$ and $P_{90}/C_{95}$ statistical proof, and mandates a fail-closed six-state digital contract.

### 2. APPLICABLE DOCUMENTS
- **Federal (`PUBLIC_DOMAIN_US_GOV`):** FALCPA; FASTER Act; 21 CFR 101.91; 21 CFR Part 117 (FSMA); FDA Food Code 2026; openFDA Enforcement API; USDA FSIS Recall API.
- **International / Consensus (`PUBLIC_FACTUAL_CLEAN`):** Codex CXS 1-1985 (2026 PAL Annex); Codex CXC 80-2020; FAO/WHO Joint Expert Consultation Reports; Allergen Bureau VITAL 4.0/4.1; AOAC OMA Appendix M; ISO/IEC 17025.
- **Knowing Food Stack:** `KHB`, `KQD`, `KPS-501`/`KKQ-501`, `KTM-700`–`730`, `KFA`, `KCC`, `KNC`, `KQP`, `KQM`.

### 3. TECHNICAL REQUIREMENTS
#### 3.1 Allergen Control Classes (`Class 0` through `Class 3`)
| Control Class | Pedigree Basis | Facility / Line Requirement | Action Level Ceiling | PAL Rule |
| :--- | :--- | :--- | :--- | :--- |
| **Class 1** *(Clinical Zero-PAL)* | **`KF-A`** ($P_{99}/C_{95}$) | Dedicated allergen-free facility/line (`KKQ-510` / `KKQ-110`) | $\le$ **Tier 1 (ED01)** Action Level | **PAL Strictly Prohibited** |
| **Class 2** *(Commercial Validated)* | **`KF-B`** ($P_{90}/C_{95}$) | Shared equipment permitted ONLY with active `KPS-501`/`KKQ-501` clearance | $\le$ **Tier 2 (ED05 / Codex 2026)** Action Level | **PAL Strictly Prohibited** |
| **Class 3** *(Quantitative PAL)* | `KF-B` or `KF-S` | Unmitigated or residual cross-contact exceeding Tier 2 Action Level | Exceeds Tier 2 Action Level | **Mandatory Quantitative PAL** naming exact analyte & risk tier |
| **Class 0** *(Statutory Uncharacterized)* | **`KF-S`** | Standard regulatory compliance only; no cross-contact quantification | Uncharacterized | Governed by FDA/USDA statutory baseline; maps to `NOT_INTENTIONALLY_INCLUDED` or `UNKNOWN` |

#### 3.2 Fail-Closed Six-State Allergen Taxonomy (`AllergenState` Enum)
Every `canonical_core.allergen_assessments` record, `KCC`, and `KRS` node shall strictly use the exact six-state enum:

| `AllergenState` Enum | Engineering Definition | Permitted Upstream Inputs | Eligible for Class 1/2? |
| :--- | :--- | :--- | :--- |
| `CONTAINS` | Deliberately formulated ingredient or FDA *"Contains"* declaration | `C`, FDA *"Contains"* | No (excluded for analyte) |
| `MAY_CONTAIN_SHARED_EQUIPMENT` | Cross-contact on shared equipment or missing/failed `KPS-501` gate | *"Shared equipment"*, *"May contain"*, failed `KKQ-501` | No (triggers Class 3) |
| `MAY_CONTAIN_SHARED_FACILITY` | Allergen present in same facility without validated dust/HVAC isolation | *"Manufactured in a facility..."* | No (triggers Class 3) |
| `NOT_INTENTIONALLY_INCLUDED` | Absent from ingredient list; cross-contact NOT independently verified | Broadline `NII`, unverified label text | **NEVER maps to `VERIFIED_FREE_FROM`** |
| `VERIFIED_FREE_FROM` | Independently verified below Tier Action Level via `KTM`, `KKQ`, `KQD` & RD/ISO 17025 sign-off | Certified `KF-A`/`KF-B` `KCC` + SHA-256 `evidence_artifacts` | **Yes** |
| `UNKNOWN` | Missing data, broadline `NK`, expired evidence, or stale formulation — **mandatory fail-closed default** | `NK`, blank field, expired `KCC` | **No** (halts certified `KRS`) |

#### 3.3 Action Level Equation & LOQ Floor Rule
$$\text{Action Level (ppm)} = \frac{\text{RfD (mg total allergenic protein)}}{M_s\text{ (kg)}}$$
**LOQ-vs-Action-Level Floor Rule:** Whenever the validated analytical $\text{LOQ}$ of the governing `KTM` exceeds the computed Action Level (common for large serving sizes $M_s \ge 200\text{ g}$ under Tier 1), analytical testing alone cannot prove compliance. The specification automatically locks to **Class 1 Dedicated Facility (`KKQ-510`)** PLUS **non-detect ($<\text{LOQ}$)** dual-method verification.

#### 3.4 Symmetric PAL Prohibition
1. **Mandatory Above Action Level:** If quantitative risk assessment or `KTM` testing demonstrates unintended presence $\ge$ Tier 2 Action Level, standardized PAL (`MAY_CONTAIN_*`) is mandatory.
2. **Prohibited Below Action Level:** Products certified to Class 1 (`KF-A`) or Class 2 (`KF-B`) are **strictly prohibited** from carrying defensive *"May Contain"* or *"Shared Facility"* statements for certified allergens. Applying defensive PAL to a certified SKU triggers a Major `KNC` and `KQP` suspension.

### 4. QUALITY ASSURANCE, DATA FIREWALL & RECALL TRIGGERS
4.1 **AI/VLM Extraction Guardrail:** Automated LLM/VLM label parsers are strictly prohibited from assigning `VERIFIED_FREE_FROM`. Transition into `VERIFIED_FREE_FROM` requires an authenticated Registered Dietitian (RD) review record or ISO/IEC 17025 lab `KCC` bound to an immutable `evidence_artifacts` SHA-256 hash.
4.2 **Clean-Room Data-Rights Firewall:** Every record carries `license_tier` $\in$ `{PUBLIC_DOMAIN_US_GOV, PUBLIC_FACTUAL_CLEAN, BRAND_CONTRIBUTED_COMMERCIAL}`. `ODBL_SHARE_ALIKE_ISOLATED` records are permanently blocked from `KAS` assessments.
4.3 **Automated Recall & Drift `KNC` Triggers:** Daily polling of openFDA Enforcement API and USDA FSIS Recall API, or silent reformulation drift detected by receiving-dock label photos, automatically opens a Critical `KNC`, revokes `VERIFIED_FREE_FROM` to `UNKNOWN`, and suspends affected `KQP` listings.

### 5. GOVERNANCE & CLINICAL VETO
Amendments to `KAS-000` require a $\ge 2/3$ supermajority vote of the General Coordination Committee (GCC). The **Clinical & Patient Safety Steering Group** holds an **absolute veto** over any proposed relaxation of RfDs, sample sizes, fail-closed states, or analytical validation criteria.

## 3.2 Full Baseline Document: KAS-001 Rev A (Peanut — *Arachis hypogaea*)

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KAS-001`** | **Rev A** | Candidate baseline | Clinical & Patient Safety Steering Group | `KAS-000`, `KTM-700`, `KTM-701`, `KTM-710`, `KTM-720`, `KPS-410`, `KPS-501` | Safety-Critical Analyte Allowable Spec | `canonical_core.allergen_assessments (allergen='peanuts')` |

### 1. SCOPE & CLINICAL BIOLOGY
1.1 **Target Analyte:** All allergenic seed storage and pathogenesis-related proteins derived from *Arachis hypogaea* (peanut), reported on a **total peanut protein** basis (mg protein/kg food = ppm).
1.2 **Key Allergenic Proteins & Thermal Stability:**
- **Ara h 2 & Ara h 6 (2S albumins):** Dominant clinical anaphylaxis elicitors; compact disulfide-bonded structures highly resistant to dry roasting ($>170^\circ\text{C}$), baking, deep-frying, and gastric digestion.
- **Ara h 1 (7S vicilin) & Ara h 3 (11S legumin):** Major seed storage proteins (~70–80% of raw protein mass); undergo Maillard glycation and thermal aggregation during high-heat roasting, sharply reducing extractability in aqueous buffers and causing false-low readings in Ara h 1-biased sandwich ELISAs.
- **Ara h 8 (PR-10) & Ara h 9 (nsLTP):** Labile/cross-reactive proteins; secondary to Ara h 2/6 for severe systemic risk.

### 2. QUANTITATIVE REFERENCE DOSES & ACTION LEVEL LOOKUP MATRIX
- **Tier 1 RfD (`KF-A` / Class 1 Clinical Floor — ED01 Basis):** **$0.20\text{ mg}$** total peanut protein per eating occasion.
- **Tier 2 RfD (`KF-B` / Class 2 Commercial Standard — Codex 2026 / ED05 Basis):** **$2.00\text{ mg}$** total peanut protein per eating occasion.
- **Whole-Peanut Conversion Factor:** Whole roasted peanut averages **$25.0\%$ total protein** (exact conversion: $1.0\text{ mg peanut protein} = 4.0\text{ mg whole peanut}$). All `KCC` reports MUST state both ppm total peanut protein and the exact kit conversion factor used.

| Reference Serving Size ($M_s$) | Tier 1 Action Level (`KF-A`, $\text{RfD}=0.2\text{ mg}$) | Tier 2 Action Level (`KF-B`, $\text{RfD}=2.0\text{ mg}$) | Compliance Gate (Assuming `KTM-700` $\text{LOQ} = 1.0\text{ ppm}$) |
| :--- | :--- | :--- | :--- |
| **15 g** ($0.015\text{ kg}$ — condiment/spice) | **$13.33\text{ ppm}$** | **$133.33\text{ ppm}$** | Analytical $U_{99,95} \le 13.33\text{ ppm}$ (Tier 1) / $U_{90,95} \le 133.33\text{ ppm}$ (Tier 2) |
| **30 g** ($0.030\text{ kg}$ — snack/bread slice) | **$6.67\text{ ppm}$** | **$66.67\text{ ppm}$** | Analytical $U_{99,95} \le 6.67\text{ ppm}$ / $U_{90,95} \le 66.67\text{ ppm}$ |
| **50 g** ($0.050\text{ kg}$ — bakery/cereal) | **$4.00\text{ ppm}$** | **$40.00\text{ ppm}$** | Analytical $U_{99,95} \le 4.00\text{ ppm}$ / $U_{90,95} \le 40.00\text{ ppm}$ |
| **100 g** ($0.100\text{ kg}$ — side dish/sauce) | **$2.00\text{ ppm}$** | **$20.00\text{ ppm}$** | Analytical $U_{99,95} \le 2.00\text{ ppm}$ / $U_{90,95} \le 20.00\text{ ppm}$ |
| **200 g** ($0.200\text{ kg}$ — entrée/purée) | **$1.00\text{ ppm}$** | **$10.00\text{ ppm}$** | At $\text{LOQ}$ floor: Tier 1 triggers **Class 1 Dedicated Facility + $<\text{LOQ}$** |
| **250 g** ($0.250\text{ kg}$ — soup/bowl) | **$0.80\text{ ppm}$** *(below LOQ)* | **$8.00\text{ ppm}$** | Tier 1 **locks to Class 1 Dedicated Facility (`KKQ-510`) + $<\text{LOQ}$** |
| **500 g** ($0.500\text{ kg}$ — full plated meal) | **$0.40\text{ ppm}$** *(below LOQ)* | **$4.00\text{ ppm}$** | Tier 1 **locks to Class 1 Dedicated Facility (`KKQ-510`) + $<\text{LOQ}$** |

### 3. MATRIX INTERFERENCE, OIL RULES & MANDATORY VERIFICATION
3.1 **Roasted, Baked & Polyphenol-Rich Matrices (Chocolate, Cocoa, Spices, Dark Breads):** Tannins and polyphenols bind peanut proteins and inhibit ELISA antibodies; dry roasting diminishes Ara h 1 solubility. Extraction shall use `KTM-700` surfactant/reducing buffer containing polyvinylpyrrolidone (PVP) or non-fat milk/fish-gelatin blocking additive (verified allergen-appropriate) and **must** undergo dual-method confirmation (`KTM-700` + second orthogonal ELISA kit targeting Ara h 2/6, or **`KTM-701` LC-MS/MS**) for `KFA` and `KF-A` qualification.
3.2 **Peanut Oil Distinction (Beyond FDA FALCPA Exemption):**
- *Highly Refined Peanut Oil (RBD — Refined, Bleached, Deodorized):* Although exempt from FALCPA declaration under 21 U.S.C. § 321(qq), Knowing Food **prohibits** unverified assumption of zero protein. For Class 1 (`KF-A`), RBD peanut oil is prohibited in peanut-free formulations; for Class 2 (`KF-B`), lot-specific `KTM-701` verification showing $< 0.5\text{ ppm}$ peanut protein is mandatory.
- *Cold-Pressed, Extruded, Gourmet, or Aromatic Peanut Oil:* Always classified as **`CONTAINS`** (`KAS-001` excluded).
- *Dedicated Frying Oil (`KPS-410` / `KKQ-410`):* Must be verified peanut-free (`KFS-5100`) with zero shared-fryer peanut/nut frying history.
3.3 **Sampling & Changeover Clearance:** Particulate commodities (flours, oats, seeds, nut-free trail mixes) require `KTM-720` ISM composite sampling ($\ge 30$ increments). Shared lines undergoing `KPS-501` changeover require `KTM-710` surface swabs ($<\text{LOQ}$, typically $< 1.0\,\mu\text{g}$ peanut protein / $100\text{ cm}^2$) and Gate 3 first-out product testing below Action Level.

## 3.3 Complete Reference Matrix: KAS-002 through KAS-016

| Spec ID | Allergen / Analyte | Tier 1 RfD (`KF-A` ED01) | Tier 2 RfD (`KF-B` Codex 2026 / ED05) | Key Allergenic Proteins | Thermal / Fermentation Epitope Risk | Mandatory Paired `KTM` Methods |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KAS-002`** | **Milk** (*Bos taurus* & ruminant) | **$0.2\text{ mg}$** | **$2.0\text{ mg}$** | Caseins (Bos d 8/9/10/11/12 — heat-stable), $\beta$-lactoglobulin (Bos d 5 — heat-labile) | Baking/UHT denatures $\beta$-LG; hydrolyzed casein breaks sandwich epitopes | `KTM-702` (Casein + $\beta$-LG ELISA) + `KTM-701` LC-MS/MS (baked/hydrolyzed) |
| **`KAS-003`** | **Egg** (*Gallus gallus* & avian) | **$0.2\text{ mg}$** | **$2.0\text{ mg}$** | Ovomucoid (Gal d 1 — heat-stable), Ovalbumin (Gal d 2 — heat-labile), Lysozyme (Gal d 4) | Baking/retort denatures ovalbumin; kits must target ovomucoid or denatured epitopes | `KTM-703` (Heat-stable Egg ELISA) + `KTM-701` LC-MS/MS |
| **`KAS-004`** | **Tree Nuts (Speciated Dash Series)** | | | | | |
| `KAS-004-01` | — Walnut (*Juglans regia*) | **$0.05\text{ mg}$** | **$1.0\text{ mg}$** | Jug r 1 (2S albumin), Jug r 2, Jug r 4 | High-heat roasting reduces extraction; particulate hazard | `KTM-704` (Speciated ELISA) + `KTM-720` ISM + `KTM-701` |
| `KAS-004-02` | — Cashew (*Anacardium occidentale*) | **$0.05\text{ mg}$** | **$1.0\text{ mg}$** | Ana o 1, Ana o 2, Ana o 3 (2S albumin) | Severe clinical potency; cross-reacts with pistachio | `KTM-704` + `KTM-720` + `KTM-701` |
| `KAS-004-03` | — Pistachio (*Pistacia vera*) | **$0.05\text{ mg}$** | **$1.0\text{ mg}$** | Pis v 1, Pis v 2, Pis v 3 | Strong ELISA cross-reactivity with cashew; LC-MS/MS for speciation | `KTM-704` + `KTM-720` + `KTM-701` |
| `KAS-004-04` | — Hazelnut (*Corylus avellana*) | **$0.1\text{ mg}$** | **$3.0\text{ mg}$** | Cor a 9, Cor a 11, Cor a 14 (heat-stable) | Dark roasting in chocolate matrices causes polyphenol interference | `KTM-704` + `KTM-720` + `KTM-701` |
| `KAS-004-05` | — Almond (*Prunus dulcis*) | **$0.1\text{ mg}$** | **$1.0\text{ mg}$** | Pru du 6 (amandin — heat-stable) | Cross-reactivity with apricot/peach kernels in ELISA; verify by LC-MS/MS | `KTM-704` + `KTM-720` + `KTM-701` |
| `KAS-004-06` | — Pecan (*Carya illinoinensis*) | **$0.1\text{ mg}$** | **$1.0\text{ mg}$** | Car i 1, Car i 2, Car i 4 | Strong homology to walnut; particulate fragmentation | `KTM-704` + `KTM-720` + `KTM-701` |
| `KAS-004-07` | — Brazil Nut (*Bertholletia excelsa*) | **$0.1\text{ mg}$** | **$1.0\text{ mg}$** | Ber e 1 (2S albumin), Ber e 2 | Extremely heat-stable 2S albumin | `KTM-704` + `KTM-720` + `KTM-701` |
| `KAS-004-08` | — Macadamia (*Macadamia integrifolia*) | **$0.1\text{ mg}$** | **$1.0\text{ mg}$** | Mac i 1, Mac i 2 | High lipid matrix requires defatting prior to extraction | `KTM-704` + `KTM-720` + `KTM-701` |
| `KAS-004-09` | — Pine Nut (*Pinus* spp.) | **$0.1\text{ mg}$** | **$1.0\text{ mg}$** | Pin p 1 (2S albumin) | Limited commercial ELISA kits; LC-MS/MS preferred | `KTM-701` LC-MS/MS + `KTM-720` |
| **`KAS-005`** | **Sesame** (*Sesamum indicum*) | **$0.1\text{ mg}$** | **$2.0\text{ mg}$** | Ses i 1, Ses i 2 (2S albumins), Ses i 3, Ses i 6 | Whole seeds resist homogenization; sesame oil retains allergenic oleosins (Ses i 4/5) | `KTM-705` (Dual-method ELISA) + `KTM-720` (cryo-milling) + `KTM-701` |
| **`KAS-006`** | **Wheat (IgE Protein)** (*Triticum* spp.) | **$0.7\text{ mg}$** | **$5.0\text{ mg}$** | Tri a 19 ($\omega$-5 gliadin), Tri a 14, albumins/globulins | Hydrolysis/fermentation destroys sandwich epitopes; distinct from celiac `KAS-010` | `KTM-706` (Sandwich or Competitive ELISA) + `KTM-701` |
| **`KAS-007`** | **Soy** (*Glycine max*) | **$0.5\text{ mg}$** | **$10.0\text{ mg}$** | Gly m 5 ($\beta$-conglycinin), Gly m 6 (glycinin), Kunitz trypsin inhibitor | Fermented soy sauce/miso degrades intact proteins; refined soy oil/lecithin requires protein check | `KTM-707` (Trypsin inhibitor/glycinin ELISA) + `KTM-701` |
| **`KAS-008`** | **Fish** (Finfish, Osteichthyes) | **$1.3\text{ mg}$** | **$5.0\text{ mg}$** | Parvalbumin ($\beta$-parvalbumin — highly heat-stable), enolase, aldolase | Parvalbumin varies $10\times$ across species (cod high vs. tuna low); gelatin/isinglass checks | `KTM-708` (Parvalbumin ELISA + PCR species ID) + `KTM-701` |
| **`KAS-009`** | **Crustacean Shellfish** | **$25.0\text{ mg}$** | **$200.0\text{ mg}$** | Tropomyosin (Pen a 1 / Lit v 1 — extremely heat-stable), arginine kinase | Retort/boiling preserves tropomyosin; cross-reacts with molluscs | `KTM-709` (Tropomyosin ELISA) + `KTM-701` |
| **`KAS-010`** | **Celiac Gluten** (Wheat, Barley, Rye, Triticale) | **$< 10\text{ ppm}$** *(Fixed Ceiling)* | **$< 20\text{ ppm}$** *(21 CFR 101.91)* | Prolamins (gliadin, hordein, secalin) & glutelins | **Critical:** Fermented/hydrolyzed (beer, soy sauce, sourdough) MUST use competitive R5/G12 ELISA, never sandwich ELISA | `KTM-715` (AOAC OMA R5 Mendez Sandwich / Competitive ELISA) |
| **`KAS-011`** | **Sulfites** ($\text{SO}_2$ equivalents) | **$< 5\text{ ppm}$** *(Fixed Ceiling)* | **$< 10\text{ ppm}$** *(21 CFR 101.100)* | Free & reversibly bound sulfur dioxide ($\text{SO}_2$) | Volatile loss during heating; matrix-bound sulfites in dried fruit/wine require distillation | `KTM-716` (AOAC Optimized Monier-Williams / LC-MS) |
| **`KAS-012`** | **Mustard** (*Sinapis alba*, *Brassica* spp.) | **$0.05\text{ mg}$** | **$1.0\text{ mg}$** | Sin a 1, Bra j 1 (2S albumins — heat-stable) | Cross-reactivity with rapeseed/canola in ELISA; confirm via PCR/LC-MS/MS | `KTM-717` (ELISA + PCR speciation) |
| **`KAS-013`** | **Celery** (*Apium graveolens*) | **$0.05\text{ mg}$** | **$1.0\text{ mg}$** | Api g 1 (heat-labile), Api g 2/6 (LTP — heat-stable) | Cross-reactivity with parsley/carrot/fennel in spice blends | `KTM-718` (Real-Time PCR + ELISA) |
| **`KAS-014`** | **Lupin** (*Lupinus* spp.) | **$2.5\text{ mg}$** | **$10.0\text{ mg}$** | Lup an 1 ($\beta$-conglutin), Lup a 1 | Structural cross-reactivity with peanut; rising use in gluten-free flours | `KTM-719` (Lupin ELISA) + `KTM-701` |
| **`KAS-015`** | **Molluscs** (Bivalves, Cephalopods, Gastropods) | **$2.0\text{ mg}$** | **$20.0\text{ mg}$** *(VITAL 4.0)* | Molluscan tropomyosin, paramyosin | Low homology to crustacean kits; requires dedicated mollusc PCR/ELISA | `KTM-714` (Mollusc ELISA / Real-Time PCR) |
| **`KAS-016`** | **Clinical Watchlist:** Alpha-Gal (Galactose-$\alpha$-1,3-galactose) & Pea/Legume Protein | Surveillance Only (Presence/Absence; Zero mammalian derivative for Alpha-Gal Class 1) | Surveillance / Declaration | Mammalian $\alpha$-gal carbohydrate epitope (beef, pork, lamb, gelatin, tallow, dairy); Pea Pis s 1/2 | Alpha-gal survives all cooking/retort; pea protein isolates concentrate Pis s 1/2 in UPFs and cross-react with peanut/lentil | `KTM-725` (Mammalian DNA PCR + $\alpha$-gal Immunoassay; Pea LC-MS/MS) |

# WP-4 · Test methods

These are proposed test methods and study designs. Performance figures and acceptance targets require independent, matrix-specific validation.

## 4.1 Master KTM-XXX Catalog

| Series | Test Method ID | Method Title & Governing Public/Consensus Anchor | Primary Paired Specs |
| :--- | :--- | :--- | :--- |
| **Physical / Rheological / IDDSI (`100`–`199`)** | `KTM-110` | Drained Weight & Fill-of-Container Determination (21 CFR 155.3 / USDA AMS) | `KFS-2100` |
| | `KTM-120` | Flour Granulation, Falling Number & Farinograph Rheology (AACCI 56-81.04 / 54-21.02) | `KFS-1100` |
| | `KTM-130` | Poultry Portion Weight, Trim, Bone & Cartilage Defect AQL Inspection (USDA IMPS/AMS) | `KFS-3100` |
| | `KTM-140` | Frying Oil Total Polar Materials (TPM), Free Fatty Acids (FFA) & Smoke Point (AOCS) | `KPS-410`, `KFS-5100` |
| | `KTM-150` | Brix Soluble Solids, Titratable Acidity & pH Calibration (AOAC 932.12 / 981.12) | `KFS-2100`, `KPS-330` |
| | `KTM-160` | IDDSI Level 4 Dysphagia Texture Battery (Fork Drip, Spoon Tilt, Fork Pressure, Syneresis) | `KPS-620`, `KKQ-620` |
| **Compositional / Nutritional (`200`–`299`)** | `KTM-210` | Proximate Analysis: Moisture, Kjeldahl/Dumas Protein ($N \times 5.7$ or $6.25$), Ash (AACCI/AOAC) | `KFS-1100`, `KFS-3100` |
| | `KTM-220` | Retained Water & Added Marinade/Solution Percentage Verification (9 CFR 381.66/381.169) | `KFS-3100` |
| | `KTM-230` | Deterministic Atwater Caloric Reconciliation & Clinical Micronutrient Audit (Na, K, P, Ca, Fe) | All `KFS`, `KCC`, `KFA` |
| **Microbiological & Mycotoxins (`300`–`399`)** | `KTM-310` | Pathogen Detection: *Salmonella* spp., STEC (O157/Big 6), *Campylobacter*, *Listeria* (FDA BAM / FSIS MLG) | `KFS-1100`, `KFS-3100`, `KPS-620` |
| | `KTM-320` | Mycotoxin Quantification: DON, Ochratoxin A, Aflatoxins by LC-MS/MS (AOAC) | `KFS-1100`, `KFS-6000` |
| | `KTM-330` | Howard Mold Count & Commercial Sterility Incubation (AOAC 965.41 / 21 CFR 113) | `KFS-2100` |
| **Chemical / Heavy Metals (`400`–`499`)** | `KTM-410` | Trace Heavy Metals (Pb, Cd, As, Hg) by ICP-MS (FDA EAM 4.7) | `KFS-1100`, `KFS-2100` |
| | `KTM-420` | Lipid Peroxide Value (AOCS Cd 8b-90) & Acrylamide by LC-MS/MS | `KPS-410`, `KFS-5100` |
| | `KTM-430` | Can Lining BPA-NI / Non-Intentional Coating Migration Screening | `KFS-2100` |
| **Allergen Assays & Sampling (`700`–`799`)** | **`KTM-700`** | **Peanut Protein Quantification by Validated ELISA** *(Full Draft Below)* | `KAS-001`, `KFS-1100`, `KPS-410` |
| | **`KTM-701`** | **Multi-Allergen Confirmatory Proteomics by LC-MS/MS** *(Full Draft Below)* | `KAS-001`–`014`, `KNC` Arbitration |
| | `KTM-702`–`709` | Analyte-Specific AOAC-Aligned ELISAs (Milk, Egg, Tree Nuts, Sesame, Wheat, Soy, Fish, Crustacean) | `KAS-002`–`009` |
| | **`KTM-710`** | **Equipment Surface Swab & Final CIP Rinse-Water Allergen Verification** *(Full Draft Below)* | `KPS-501`, `KKQ-501`, `KPS-620` |
| | `KTM-714`–`719` | Extended Allergen Methods (Molluscs, R5/G12 Gluten, Monier-Williams Sulfites, Mustard, Celery, Lupin) | `KAS-010`–`015` |
| | **`KTM-720`** | **Heterogeneous Particulate & Lot Composite Sampling Plan** *(Full Draft Below)* | `KAS-001`, `KAS-004`, `KAS-005`, `KFS-1100` |
| | `KTM-725` | Alpha-Gal Mammalian DNA/Epitope & Pea Protein Watchlist Assay | `KAS-016` |
| | **`KTM-730`** | **Analytical Kit Method Bridging & ISO/IEC 17025 Inter-Lab Ring Trial** *(Full Draft Below)* | `KQD`, `KQM`, `KAS-000` |
| **Statistical Protocols (`800`–`899`)** | `KTM-810` | Left-Censored Analytical Dataset Estimation (MLE/Tobit, ROS, Kaplan-Meier) | `KHB`, `KQD` |
| | `KTM-820` | MMPDS-Aligned Tolerance Limit Computation & CUSUM Drift Surveillance | `KHB`, `KQD`, `KQP` |

## 4.2 Full Baseline Drafts of 5 Core Test Methods (KTM-700 – KTM-730)

### METHOD 1: `KTM-700 Rev A` — Peanut Protein Quantification by Validated ELISA

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KTM-700`** | **Rev A** | Candidate baseline | Analytical & Food Science Committee | `KAS-001`, `KTM-701`, `KTM-720`, `KTM-730`, `KCC` | ASTM / AOAC / SAE NDT Method | `canonical_core.evidence_artifacts` |

1. **Scope & Principle:** Quantitative determination of *Arachis hypogaea* total peanut protein in raw, cooked, baked, fat-rich, and polyphenol-rich food matrices using an **AOAC OMA Appendix M** validated quantitative sandwich ELISA calibrated to NIST SRM 2387 (Peanut Butter) or MoniQA/VITAL-traceable peanut protein reference material.
2. **Laboratory & Kit Qualification:** Testing for `KF-A`, `KF-B`, `KFA`, or `KQD` submissions shall be executed exclusively by an **ISO/IEC 17025** accredited laboratory whose scope explicitly includes peanut ELISA. Kits must demonstrate validated recovery on the target matrix class (raw, baked, dark chocolate, high-fat) and achieve $\text{LOQ} \le 1.0\text{ ppm}$ total peanut protein ($\le 4.0\text{ ppm}$ whole peanut) for Class 1 applications.
3. **Sample Prep & Matrix Extraction Guardrails:**
   - Homogenize entire `KTM-720` composite sample to $< 500\,\mu\text{m}$ prior to withdrawing duplicate $5.0 \pm 0.1\text{ g}$ analytical portions.
   - *Tannin/Polyphenol Matrices (cocoa, chocolate, cinnamon, spices, dark berries):* Add validated polyphenol-binding additive (e.g., $10\%\text{ w/w}$ non-fat dry milk *only if milk is not a co-analyzed analyte*, or $2\%\text{ w/v}$ fish gelatin + $1\%\text{ PVP}$) to extraction buffer to prevent false-negative antibody sequestration.
   - *High-Heat Roasted / Baked Matrices:* Use hot extraction ($60^\circ\text{C}$ for $15\text{ min}$) with surfactant/reducing buffer (e.g., SDS + sulfite/2-ME or kit-validated chaotropic buffer) to solubilize heat-aggregated Ara h 1/3 and expose Ara h 2/6 epitopes.
4. **Calibration, Spike Recovery & Acceptance Criteria:**
   - Standard curve: Minimum 5 non-zero standards plus blank; 4-parameter logistic (4PL) fit with $R^2 \ge 0.990$; duplicate well $\text{CV} \le 15\%$ ($\le 10\%$ for `KF-A`).
   - Matrix Spike Recovery (mandatory on every new matrix and 1 per 20 routine samples): Fortify blank matrix at $2\times\text{LOQ}$ and at the target `KAS-001` Action Level. Acceptance band: **$50\%\text{ – }150\%$** (AOAC Appendix M / `KF-B` commercial standard) and **$70\%\text{ – }130\%$** (**`KF-A` Knowing Food extension**). Recovery $< 50\%$ invalidates the assay and mandates **`KTM-701` LC-MS/MS**.
   - LOQ/LOD: Determined experimentally per matrix as $\text{LOD} = \bar{x}_{\text{blank}} + 3.3\,s_{\text{blank}}$ and $\text{LOQ} = \bar{x}_{\text{blank}} + 10\,s_{\text{blank}}$ verified by acceptable recovery and precision ($\text{RSD}_r \le 20\%$) at LOQ.
5. **Reporting & Mandatory Dual-Method Confirmation:** Every `KCC` record shall report: (a) kit vendor/lot/antibody target, (b) exact result in **ppm total peanut protein**, (c) whole-peanut conversion factor ($4.0\times$ unless kit-specific verified), (d) matrix $\text{LOQ}$, and (e) spike recovery %. **Dual-method confirmation** (second orthogonal ELISA kit targeting distinct epitopes OR `KTM-701` LC-MS/MS) is mandatory for: (i) all `KF-A` `KQD` qualification lots, (ii) all `KFA` submissions, (iii) roasted/baked/chocolate/oil matrices, and (iv) any positive detection exceeding $50\%$ of Action Level.

---

### METHOD 2: `KTM-701 Rev A` — Multi-Allergen Confirmatory Proteomics by LC-MS/MS

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KTM-701`** | **Rev A** | Candidate baseline | Analytical & Food Science Committee | `KAS-001`–`014`, `KTM-700`, `KNC`, `KQD` | Reference Confirmatory Analytical Standard | `canonical_core.evidence_artifacts` |

1. **Scope & Mandatory Triggers:** High-specificity confirmatory quantification of allergenic marker peptides via liquid chromatography coupled to triple-quadrupole tandem mass spectrometry (UHPLC-ESI-MS/MS in Multiple Reaction Monitoring [MRM] mode). `KTM-701` is **mandatory** whenever: (a) matrices are thermally denatured, dark-roasted, hydrolyzed, or fermented (where ELISA epitopes collapse), (b) ELISA matrix spike recovery falls outside $50\%\text{–}150\%$, (c) tree-nut speciation is disputed (e.g., cashew vs. pistachio, walnut vs. pecan), or (d) an arbitration `KNC` occurs between buyer and supplier.
2. **Sample Extraction & Tryptic Digestion:** Defat high-lipid samples ($>15\%$ fat) with hexane; extract proteins in urea/Tris-HCl buffer ($\text{pH } 8.2$); reduce disulfide bonds with DTT ($10\text{ mM}$, $60^\circ\text{C}$, $30\text{ min}$); alkylate with iodoacetamide ($25\text{ mM}$, dark, $30\text{ min}$); digest with sequencing-grade trypsin (1:50 enzyme:protein, $37^\circ\text{C}$, $16\text{ h}$); quench with formic acid and clean up via C18 SPE.
3. **Target Marker Peptides & MRM Transitions (Selected Core Panel):**

| Analyte (`KAS`) | Source Protein | Target Tryptic Marker Peptide | Quantifier / Qualifier Ion Criteria | Isotopically Labeled IS |
| :--- | :--- | :--- | :--- | :--- |
| **Peanut (`KAS-001`)** | Ara h 2 / Ara h 3 | `NLPQQC*GLR` (Ara h 2); `SPDIYNPQAGSLK` (Ara h 3) | $\ge 3$ MRM transitions; ion ratio within $\pm 20\%$ of standard | Heavy $^{13}\text{C}/^{15}\text{N}$ AQUA peptide spiked pre-digestion |
| **Milk (`KAS-002`)** | $\alpha_{S1}$-Casein (Bos d 9) / $\beta$-LG (Bos d 5) | `FFVAPFPEVFGK` ($\alpha_{S1}$-casein); `TPEVDDEALEK` ($\beta$-LG) | $\ge 3$ MRM transitions; $\text{RT} \pm 0.1\text{ min}$ | Heavy AQUA peptide pair |
| **Egg (`KAS-003`)** | Ovalbumin (Gal d 2) / Ovomucoid (Gal d 1) | `GGLEPINFQTAADQAR` (Gal d 2); `AFKDEDTQAMPFR` (Gal d 2) | $\ge 3$ MRM transitions; $\text{S/N} \ge 10$ at LOQ | Heavy AQUA peptide pair |
| **Hazelnut (`KAS-004-04`)** | Cor a 9 | `ALPDDVLANAFQISR` | $\ge 3$ MRM transitions | Heavy AQUA peptide |
| **Cashew (`KAS-004-02`)** | Ana o 2 | `ADIYTPEVGR` | $\ge 3$ MRM transitions (zero pistachio overlap) | Heavy AQUA peptide |
| **Sesame (`KAS-005`)** | Ses i 6 | `AFDAELLSEAFQISR` | $\ge 3$ MRM transitions | Heavy AQUA peptide |
| **Soy (`KAS-007`)** | Glycinin G1 (Gly m 6) | `VLIVPQNFVVAAR` | $\ge 3$ MRM transitions | Heavy AQUA peptide |

4. **Quantification & Acceptance:** Matrix-matched calibration using isotopically labeled internal standards (AQUA peptides) corrects ion suppression; peptide-to-total-protein conversion factors are anchored to AOAC/MoniQA consensus tables. Identification requires $\ge 2$ unique peptides per allergen (or 1 proteotypic peptide with $\ge 3$ conforming MRM transitions for low-abundance analytes) with ion ratio tolerance $\pm 20\%$ and recovery $70\%\text{–}120\%$.

---

### METHOD 3: `KTM-710 Rev A` — Equipment Surface Swab & Final CIP Rinse-Water Allergen Verification

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KTM-710`** | **Rev A** | Candidate baseline | Special Processes & Sanitation Committee | `KPS-501`, `KKQ-501`, `KPS-620`, `KAS-000` | NDT Surface Cleanliness Verification | `canonical_core.evidence_artifacts` |

1. **Scope & Prohibition on ATP-Only Release:** Governs environmental surface swabbing and final Clean-In-Place (CIP) rinse-water sampling following `KPS-501` allergen changeover. **Engineering Invariant:** ATP bioluminescence testing is **strictly non-compliant** as a sole allergen release gate because refined nut/sesame oils, dry protein films, and allergen-containing chemical isolates produce false-negative ATP readings.
2. **Surface Swab Protocol:**
   - **Standardized Area:** Swab exactly **$100\text{ cm}^2$** ($10\text{ cm} \times 10\text{ cm}$) using a sterile single-use template (or exact equivalent surface area on irregular nozzles, gaskets, and blender blades, documented on the `KCC`).
   - **Wet vs. Dry Swabbing:** Use pre-moistened kit extraction-buffer swabs for dry/baked stainless surfaces (Type II/III); use dry swabs only when capturing residual moisture droplets. Swab in three directional passes (horizontal, vertical, diagonal) while rotating the swab tip.
   - **Sampling Locations:** Minimum **5–10 worst-case hard-to-clean sites** identified in the facility `KKQ-501` Sanitation Map (dead legs, filler pistons, valve seats, conveyor scrapers, gasket grooves, blender shaft seals).
3. **Final CIP Rinse-Water Protocol:** Collect $50\text{ mL}$ from the lowest-point drain and furthest-point return manifold during the final 30 seconds of `KPS-501` Step 5 potable post-rinse; neutralize any residual sanitizer (e.g., sodium thiosulfate for chlorine) verified not to interfere with ELISA/LFD antibodies.
4. **Assay Selection & Hard Acceptance Criteria:**
   - Routine line clearance (Gate 2): Validated allergen-specific quantitative ELISA or AOAC-validated high-sensitivity Lateral Flow Device (LFD) with verified cut-off $\le 1.0\text{–}2.5\,\mu\text{g}$ allergenic protein / $100\text{ cm}^2$ (surface) or $\le 1.0\text{ ppm}$ (rinse water).
   - `KFA` 3-cycle validation (`KPS-501`): Quantitative ELISA mandatory on 100% of swab/rinse samples.
   - **Hard Acceptance Criterion:** **100% Non-Detect ($<\text{LOQ}$)** across all sampled sites and final rinse points. Any single positive reading triggers an immediate `KNC` and full re-clean from Step 2.

---

### METHOD 4: `KTM-720 Rev A` — Heterogeneous Particulate & Lot Composite Sampling Plan

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KTM-720`** | **Rev A** | Candidate baseline | Analytical & Statistical Sampling Committee | `KHB`, `KQD`, `KAS-001`, `KAS-004`, `KAS-005`, `KFS-1100` | MIL-STD-1916 / Aerospace Lot Acceptance Sampling | `canonical_core.evidence_artifacts` |

1. **Scope:** Establishes statistically defensible lot composite sampling using **Incremental Sampling Methodology (ISM)** so analytical labs receive representative material for both homogeneous and heterogeneous particulate foods.
2. **Minimum Lot Sampling Matrix:**

| Matrix Category | Cross-Contact Physics | Minimum Increments ($m$) | Increment Mass | Total Composite Mass ($M_{\text{comp}}$) | Pre-Analysis Homogenization |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Dry Grains, Flours, Oats, Spices, Granola** | Heterogeneous particulate (nut fragments, seeds) | **$\ge 30$ increments** (stratified across start/mid/end & bag/tote depths) | $100\text{–}200\text{ g}$ | **$3.0\text{ – }6.0\text{ kg}$** | Riffle-split only AFTER full-composite milling to $<500\,\mu\text{m}$ (cryo-mill for oily seeds/nuts) |
| **Solid Packaged Units (Baked, Meat, Cans)** | Unit-to-unit & within-unit variance | **$\ge 10$ units** (start, mid, end of run) | Full unit or $\ge 200\text{ g}$ | **$2.0\text{ – }5.0\text{ kg}$** | High-shear Robot Coupe / industrial bowl chopper to uniform paste before sub-sampling |
| **Liquids, Sauces, Oils, Slurries** | Homogeneous (after agitation) | **$\ge 5$ increments** (post-agitation or inline drip sampler) | $200\text{ mL}$ | **$1.0\text{ L}$** | Mechanical vortex/inversion mixing immediately prior to duplicate $5.0\text{ g}$ aliquot draw |

3. **First-Out Bias Rule (Changeover Validation):** During `KPS-501` Gate 3 product validation, sampling is deliberately **non-random**: the very first 10 retail/case units exiting the filler (highest cross-contact probability) MUST be composited separately from mid-run and tail-run composites.

---

### METHOD 5: `KTM-730 Rev A` — Analytical Kit Method Bridging & ISO/IEC 17025 Inter-Lab Ring Trial Protocol

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KTM-730`** | **Rev A** | Candidate baseline | Analytical & Statistical Sampling Committee | `KQD`, `KHB`, `KTM-700`, `KAS-000` | NADCAP Proficiency Testing & Method Equivalency | `canonical_core.evidence_artifacts` |

1. **Scope:** Prevents silent analytical drift when a laboratory or manufacturer changes ELISA kit vendors, antibody lots, or extraction buffers without invalidating historical `KQD` datasets.
2. **Mandatory Kit Method Bridging Study (Vendor/Kit Switch):**
   - **Panel:** Prepare $n = 24$ matrix-matched specimens across 4 concentration levels ($0$ [blank], $1\times\text{LOQ}$, $0.5\times\text{Action Level}$, $1.5\times\text{Action Level}$; 6 replicates per level) using identical incurred/homogenized test material.
   - **Parallel Execution:** Analyze split specimens concurrently using Legacy Kit ($X$) and Candidate Kit ($Y$).
   - **Statistical Equivalence Criteria (Passing-Bablok / Deming Regression & Bland-Altman):**
     1. Slope $95\%$ CI contains $1.00$ within tolerance band $[0.85, 1.15]$.
     2. Intercept $95\%$ CI contains $0$ within $\pm 0.5\times\text{LOQ}$.
     3. Mean relative bias $\le \pm 15\%$ across all positive levels; $0\%$ false negatives at $0.5\times$ and $1.5\times$ Action Level.
   - Failure of any criterion prohibits seamless `KQD` continuation and triggers a mandatory `KFA` re-baselining.
3. **ISO/IEC 17025 Inter-Laboratory Ring Trial Protocol (for `KF-A` Qualification):**
   - Minimum **$p \ge 3$ independent ISO/IEC 17025 laboratories** (target $p = 5$ for Foundation-published `KQD` benchmarks) analyze blinded, incurred matrix samples across 3 concentration tiers in triplicate ($n = 9$ per lab per matrix).
   - Calculate repeatability ($\text{RSD}_r \le 15\%$), reproducibility ($\text{RSD}_R \le 25\%$), and laboratory $z$-scores per ISO 13528:
     $$z_i = \frac{x_i - \hat{X}}{\hat{\sigma}}$$
     Participating labs must maintain $|z_i| \le 2.0$ to remain listed on the Knowing Food Accredited Lab Registry.

# WP-5 · Food materials and standard items

These are draft food configurations. Proposed limits, yields and statutory interpretations await technical and legal review.

## 5.1 Seed Catalog Blueprint: First 100 Pareto KFS Specifications

Prioritized from real institutional broadline spend (mirroring the audited 324-SKU commercial foodservice profile) and high-impact retail/clinical nutrition staples, separating **Tier 1 Strict Commodity** (hard physical parity) from **Tier 2 Functional Equivalence** (tolerance-band parity with explicit `variance_notes`):

| `KFS` Series | Count | Tier Mix | Priority `KFS` Spec Examples (Representative Pareto Set) | Exact Public-Domain Anchor (`PUBLIC_DOMAIN_US_GOV`) |
| :--- | :--- | :--- | :--- | :--- |
| **`1000`–`1999` Grains, Flours, Pasta & Bakery** | **14** | 11 Tier 1 / 3 Tier 2 | `KFS-1100` HRW Bread Flour; `KFS-1105` AP Unbleached Flour; `KFS-1110` Whole Wheat Flour; `KFS-1120` Cornmeal; `KFS-1200` Rolled Oats (GF); `KFS-1210` Long-Grain Parboiled Rice; `KFS-1220` Brown Rice; `KFS-1300` Semolina Elbow Macaroni; `KFS-1310` GF Brown Rice Pasta; `KFS-1400` Enriched White Bread (Tier 2); `KFS-1410` Whole-Grain Dinner Roll (Tier 2); `KFS-1420` Corn Tortilla 6"; `KFS-1430` Flour Tortilla 10" (Tier 2); `KFS-1500` Panko Breadcrumbs (GF/Regular) | 21 CFR Part 137 & 139; USDA AMS CIDs (A-A-20126 Flour, A-A-20062 Pasta, A-A-20124 Oats, A-A-20055 Rice); USDA FBG |
| **`2000`–`2999` Produce (Canned, Frozen, Fresh)** | **22** | 20 Tier 1 / 2 Tier 2 | **`KFS-2100` Canned Diced Tomatoes**; `KFS-2105` Canned Crushed Tomatoes; `KFS-2110` Tomato Puree; `KFS-2120` Canned Green Beans; `KFS-2130` Canned Sweet Corn; `KFS-2140` Canned Peaches in Juice; `KFS-2150` Canned Applesauce Unsweetened; `KFS-2200` IQF Chopped Spinach; `KFS-2210` IQF Broccoli Florets; `KFS-2220` IQF Peas & Carrots; `KFS-2230` IQF Cut Green Beans; `KFS-2240` IQF Strawberries; `KFS-2250` IQF Blueberries; `KFS-2260` Frozen Straight-Cut Fries (Tier 2); `KFS-2270` Dehydrated Potato Flakes (Tier 2); `KFS-2300` Fresh Russet Potatoes; `KFS-2310` Fresh Yellow Onions; `KFS-2320` Fresh Carrots; `KFS-2330` Fresh Celery; `KFS-2340` Fresh Iceberg/Romaine; `KFS-2350` Fresh Red Apples; `KFS-2360` Fresh Bananas | 21 CFR Parts 145–155; USDA AMS Grade Standards (Canned Tomatoes 52.5161, Frozen Vegetables, Fresh Produce); USDA FDC & HB 102 |
| **`3000`–`3999` Poultry, Meat & Seafood** | **18** | 15 Tier 1 / 3 Tier 2 | **`KFS-3100` Chicken Breast B/S**; `KFS-3110` Chicken Thighs B/S; `KFS-3120` Ground Turkey 85/15; `KFS-3130` Oven-Roasted Turkey Breast Deli (Tier 2); `KFS-3200` Ground Beef 80/20; `KFS-3205` Ground Beef 90/10; `KFS-3210` Beef Chuck Roast; `KFS-3220` Beef Top Round; `KFS-3230` Beef Patties 4 oz IQF; `KFS-3300` Pork Loin Boneless; `KFS-3310` Pork Shoulder Butt; `KFS-3320` Sliced Bacon 14/18 ct (Tier 2); `KFS-3330` Cooked Ham Water-Added (Tier 2); `KFS-3400` Atlantic Salmon Fillet IQF; `KFS-3410` Alaska Pollock Fillet IQF; `KFS-3420` Canned Chunk Light Tuna in Water; `KFS-3430` Raw Shrimp P&D 31/40; `KFS-3440` Tilapia Fillet IQF | USDA IMPS/NAMP (Series 100 Beef, 400 Pork, 700/Poultry CIDs); 9 CFR 319 & 381; USDA Meat/Poultry Cooking Yields R2 |
| **`4000`–`4999` Dairy & Eggs** | **14** | 11 Tier 1 / 3 Tier 2 | `KFS-4100` Butter Unsalted Grade AA; `KFS-4105` Butter Salted; `KFS-4110` Whole Milk Fluid; `KFS-4115` 2% Milk; `KFS-4120` Half & Half 10.5% UHT; `KFS-4125` Heavy Whipping Cream 36%; `KFS-4130` Plain Greek Yogurt; `KFS-4140` Cheddar Cheese Mild Shredded; `KFS-4145` Mozzarella LMPS Shredded; `KFS-4150` Processed American Cheese Sliced (Tier 2); `KFS-4155` Cottage Cheese 2%; `KFS-4200` Liquid Whole Egg Pasteurized; `KFS-4210` Shell Eggs Grade A Large; `KFS-4300` Oat Milk Barista/Clinical (Tier 2); `KFS-4310` Soy Milk Unsweetened (Tier 2) | 21 CFR Parts 131, 133, 160; USDA AMS Dairy/Egg Grades & CIDs (A-A-20099 Cheese, A-A-20312 Eggs) |
| **`5000`–`5999` Oils, Fats & Dressings** | **8** | 5 Tier 1 / 3 Tier 2 | `KFS-5100` High-Oleic Sunflower Frying Oil; `KFS-5110` Canola Oil RBD; `KFS-5120` Extra Virgin Olive Oil; `KFS-5130` Soybean Oil RBD; `KFS-5140` Pan Release Spray (Non-Soy); `KFS-5500` Buttermilk Ranch Dressing (Tier 2); `KFS-5510` Heavy-Duty Mayonnaise (Tier 2); `KFS-5520` Italian Vinaigrette (Tier 2) | 21 CFR Part 169; Codex CXS 210 & 33; USDA CIDs (A-A-20091 Salad Oils, A-A-20140 Mayonnaise) |
| **`6000`–`6999` Legumes, Nuts & Seeds** | **6** | 5 Tier 1 / 1 Tier 2 | `KFS-6100` Black Beans Canned Low-Sodium; `KFS-6110` Pinto Beans Dry; `KFS-6120` Chickpeas Canned; `KFS-6200` Firm Tofu; `KFS-6300` Roasted Sunflower Seed Butter (Tier 2); `KFS-6310` Creamy Peanut Butter (Class 0/Contains) | USDA AMS Bean/Peanut Butter CIDs (A-A-20328); 21 CFR 164.150 |
| **`7000`–`7999` Sauces, Stocks & Condiments** | **10** | 4 Tier 1 / 6 Tier 2 | `KFS-7100` Chicken Stock Low-Sodium (Tier 2); `KFS-7110` Vegetable Broth Low-Sodium (Tier 2); `KFS-7200` Tomato Ketchup Grade A (Tier 2); `KFS-7210` Yellow Mustard; `KFS-7220` Tamari Gluten-Free Soy Sauce (Tier 2); `KFS-7230` Distilled White Vinegar 5%; `KFS-7240` Apple Cider Vinegar; `KFS-7300` Marinara Sauce Low-Sodium (Tier 2); `KFS-7400` Tomato Paste 26% NTSS; `KFS-7500` Granulated Garlic & Black Pepper (Irradiated/Steam) | 21 CFR 155.194; USDA AMS CIDs (A-A-20003 Ketchup, A-A-20120 Spices, A-A-20149 Vinegar) |
| **`8000`–`8999` Beverages & Clinical Liquids** | **4** | 2 Tier 1 / 2 Tier 2 | `KFS-8100` 100% Apple Juice; `KFS-8110` 100% Orange Juice; `KFS-8500` Pre-Thickened Water IDDSI Level 2 (Tier 2); `KFS-8510` Pre-Thickened Water IDDSI Level 3 (Tier 2) | 21 CFR Part 146; IDDSI Standards; USDA Juice CIDs |
| **`9000`–`9999` Functional Additives & Thickeners** | **4** | 4 Tier 1 | `KFS-9100` Baking Powder Double-Acting Aluminum-Free; `KFS-9110` Granulated Cane Sugar; `KFS-9200` Cornstarch Native; `KFS-9300` Xanthan Gum Dysphagia Thickener | 21 CFR Parts 172–184; FCC; USDA Sugar/Starch CIDs |
| **TOTAL** | **100** | **77 Tier 1 / 23 Tier 2** | *Covers ~80% of recurring commercial/senior-living food spend and core clinical nutrition menus* | *100% `PUBLIC_DOMAIN_US_GOV` / `PUBLIC_FACTUAL_CLEAN`* |

## 5.2 Full Publication-Grade Draft: KFS-1100 Rev A (Wheat Flour, HRW, Bread Grade)

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KFS-1100`** | **Rev A** | Candidate baseline | Cereal & Grain Technical Committee | `KAS-000`, `KAS-001`, `KAS-006`, `KAS-010`, `KPS-501`, `KTM-120`, `KTM-210`, `KTM-310`, `KTM-700`, `KTM-720` | SAE AMS / Boeing BMS + NAS Standard Item Table | `canonical_core.food_specifications` |

### 1. SCOPE & STANDARD ITEM CONFIGURATIONS (`KFS-1100-YYYY`)
1.1 **Scope:** Vendor-neutral compositional, rheological, microbiological, mycotoxin, nutritional, and allergen engineering requirements for unbleached, unbromated, roller-milled Hard Red Winter (HRW) bread-grade wheat flour ($11.5\text{–}12.5\%$ protein). Bleached, bromated, or soft-wheat flours are **non-substitutable**.
1.2 **Standard Item Configuration Table:**

| Standard Item ID | Allergen Class & Pedigree (`KAS-000`) | Enrichment (21 CFR 137.165) | Heat-Treated / Malted Barley | Pack Configuration | Required `KQM` (`KKQ`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`KFS-1100-0001`** | **Class 1 (`KF-A`)** — Dedicated non-wheat allergen-free | Enriched | Raw; Malted barley $\le 0.5\%$ | 50 LB multi-wall kraft bag | `KKQ-110` Dedicated Mill |
| **`KFS-1100-0002`** | **Class 1 (`KF-A`)** — Dedicated non-wheat allergen-free | Unenriched | Raw; **Malted barley-free** | 50 LB multi-wall kraft bag | `KKQ-110` Dedicated Mill |
| **`KFS-1100-0003`** | **Class 2 (`KF-B`)** — Validated shared packaging (`KPS-501`) | Enriched | Raw; Malted barley $\le 0.5\%$ | 2/25 LB case or 50 LB bag | `KKQ-501` Type II |
| **`KFS-1100-0004`** | **Class 0 (`KF-S`)** — Statutory regulatory baseline | Enriched | Raw; Malted barley $\le 0.5\%$ | 50 LB bag or 5 LB retail | FDA registered mill |
| **`KFS-1100-0005`** | **Class 1 (`KF-A`)** — Dedicated non-wheat allergen-free | Enriched | **Validated Heat-Treated** (5-log kill) | 50 LB moisture-barrier bag | `KKQ-110` + `KKQ-420` |

### 2. APPLICABLE DOCUMENTS
- **Statutory Baseline (`PUBLIC_DOMAIN_US_GOV`):** FDA 21 CFR 137.105 (Flour), 21 CFR 137.165 (Enriched Flour), USDA AMS CID A-A-20126, USDA FDC, FDA CPG Sec. 555.400 (DON advisory $\le 1.0\text{ ppm}$).
- **Consensus & Knowing Food Standards:** Codex CXS 152-1985; AACCI 44-15.02, 46-30.01, 08-01.01, 56-81.04, 54-21.02; `KAS-000`, `KAS-001`, `KTM-120`, `KTM-210`, `KTM-310`, `KTM-320`, `KTM-410`, `KTM-700`, `KTM-720`, `KHB`, `KQD`, `KFA`, `KCC`, `KNC`.

### 3. TECHNICAL REQUIREMENTS
3.1 **Composition & Statutory Ash Ceiling:** 100% cleaned HRW wheat (*Triticum aestivum*), excluding durum. Prohibited agents: potassium bromate, ADA, benzoyl peroxide, chlorine gas/dioxide. Statutory moisture-free ash ceiling (21 CFR 137.105):
$$\text{Ash}_{\text{MFB}} \le \left(\frac{1}{20} \times \text{Protein \%}_{\text{MFB}}\right) + 0.35\%$$
3.2 **Rheological & Culinary Physics Allowables (14.0% Moisture Basis):**

| Parameter | Nominal | Tolerance Band (`KF-B`/`KF-A` Extension) | Statutory Baseline (`KF-S`) | Test Method |
| :--- | :--- | :--- | :--- | :--- |
| **Protein (14% MB)** | 12.0% | **$11.5\% \text{ – } 12.5\%$** | None | `KTM-210` (AACCI 46-30.01, $N\times 5.7$) |
| **Moisture** | 13.4% | **$12.5\% \text{ – } 14.0\%$** | $\le 15.0\%$ (21 CFR 137.105) | `KTM-210` (AACCI 44-15.02) |
| **Ash (14% MB)** | 0.52% | **$0.48\% \text{ – } 0.56\%$** | Per §3.1 Equation | `KTM-210` (AACCI 08-01.01) |
| **Falling Number** | 285 s | **$250 \text{ – } 320\text{ s}$** | None | `KTM-120` (AACCI 56-81.04) |
| **Granulation** | $\ge 99\%$ | **$\ge 98.0\%$ thru No. 70 ($212\,\mu\text{m}$)** | $\ge 98\%$ | `KTM-120` (21 CFR 137.105) |
| **Farinograph Absorption / Stability** | 62.0% / 10.0 min | **$60.0\%\text{–}64.0\%$ / $8.0\text{–}14.0\text{ min}$** | None | `KTM-120` (AACCI 54-21.02) |
| **Bulk Density (Sifted)** | 120 g/cup | **$116 \text{ – } 124\text{ g} / 236.6\text{ mL}$** | None | `ingredient_densities` |

3.3 **Allergen, Microbiological, Mycotoxin & Nutrition Ceilings:**
- **Allergens (`KAS-000`):** `wheat = CONTAINS`, `gluten = CONTAINS` (plus `barley = CONTAINS` if malted barley used). For `-0001`, `-0002`, `-0005`: `peanuts` (`KAS-001`), `tree_nuts`, `sesame`, `milk`, `eggs`, `soybeans`, `mustard`, `lupin` = **`VERIFIED_FREE_FROM`** at Tier 1 backed by `KF-A` `KQD`.
- **Pathogens (`KTM-310`):** *Salmonella* spp. Negative/25 g ($n=5$); STEC (O157:H7, O26, O121) Negative/25 g ($n=5$). Raw configs (`-0001`–`-0004`) require a downstream kill-step `KPS`; `-0005` requires validated 5-log thermal reduction (`KPS-420`/`KKQ-420`).
- **Contaminants (`KTM-320`/`410`):** APC $\le 50,000\text{ CFU/g}$; Yeast/Mold $\le 1,000\text{ CFU/g}$; DON $\le 1.0\text{ ppm}$; Ochratoxin A $\le 3.0\text{ ppb}$; Cd $\le 0.1\text{ ppm}$; Pb $\le 0.05\text{ ppm}$; $\ge 10,000\text{ Gauss}$ magnet traps + $\le 500\,\mu\text{m}$ control sifter.
- **Nutrition/UPF/FSMA 204:** Atwater sanity $\le 20\%$ (`KTM-230`); `NOVA 1–2` zero UPF markers; `is_ftl_candidate = False`.

### 4. QUALIFICATION & QA PROVISIONS
Class 1/2 configs require active `KQM`, approved 3-form `KFA`, and pooled `KQD` data (`KTM-720` sampling) prior to `KQP` listing. Every lot emits a JSON-LD `KCC` with rheological measurements, DON screen, `KTM-700` allergen result, and SHA-256 `evidence_artifacts`. Any breach opens a `KNC`.

### 5. PACKAGING, STORAGE & DIGITAL `KCC`
`packaging_hierarchy_jsonb` specifies exact 50 LB / 2×25 LB net/gross weights (`is_catch_weight = false`); `storage_profile_jsonb`: `ambient`, $50^\circ\text{F}\text{–}75^\circ\text{F}$, $\text{RH} \le 65\%$, max 270 days. GS1 Digital Link URI: `.../01/{gtin}/10/{lot}`.

### 6. ORDERING DATA
Procurement bid sheets and `KRS` nodes shall specify exact configuration and revision: **`KFS-1100-0001 Rev A`**.

## 5.3 Full Publication-Grade Draft: KFS-2100 Rev A (Tomatoes, Canned, Diced)

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KFS-2100`** | **Rev A** | Candidate baseline | Produce & Preserved Foods Technical Committee | `KAS-000`, `KTM-110`, `KTM-150`, `KTM-330`, `KTM-410`, `KTM-430`, `KPS-501` | SAE AMS / USDA AMS CID + NAS Dash Table | `canonical_core.food_specifications` |

### 1. SCOPE & STANDARD ITEM CONFIGURATIONS (`KFS-2100-YYYY`)
1.1 **Scope:** Vendor-neutral material, drained-weight, cut-geometry, sensory, retort-sterility, can-lining, and allergen requirements for thermally processed canned diced tomatoes (*Solanum lycopersicum*) packed in tomato juice. Anchored to FDA 21 CFR 155.190 and USDA Grade Standards for Canned Tomatoes (7 CFR § 52.5161–52.5171).
1.2 **Standard Item Configuration Table:**

| Standard Item ID | USDA Grade & Cut | Salt / Flavoring | Pack Configuration | Min Drained Weight (Ratio) | Allergen Class (`KAS-000`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`KFS-2100-0001`** | **US Grade A (Fancy)**, $\frac{1}{2}$-inch dice | **No Salt Added** ($\le 25\text{ mg Na}/100\text{ g}$) | **6 / #10 cans** ($102\text{ oz}$ net/can; $38.25\text{ lb}$ net/case) | **$\ge 63.0\text{ oz}$/can** ($61.76\%$; $23.625\text{ lb}$/case) | Class 2 (`KF-B`, shared cannery `KKQ-501`) |
| **`KFS-2100-0002`** | **US Grade A (Fancy)**, $\frac{1}{2}$-inch dice | **Salted** ($140\text{–}220\text{ mg Na}/100\text{ g}$) | 6 / #10 cans ($102\text{ oz}$ net/can) | $\ge 63.0\text{ oz}$/can ($61.76\%$) | Class 2 (`KF-B`) |
| **`KFS-2100-0003`** | **US Grade A (Fancy)**, $\frac{1}{2}$-inch dice | **No Salt Added** (Clinical/Cardiac) | 6 / #10 cans ($102\text{ oz}$ net/can) | $\ge 63.0\text{ oz}$/can ($61.76\%$) | **Class 1 (`KF-A`)** — Dedicated Big-9-Free Cannery (`KKQ-510`) |
| **`KFS-2100-0004`** | **US Grade A (Fancy)**, $\frac{1}{2}$-inch dice | **Fire-Roasted**, No Salt Added | 12 / 28 oz retail cans ($21.0\text{ lb}$ net/case) | $\ge 17.3\text{ oz}$/can ($61.79\%$) | Class 2 (`KF-B`) |

### 2. APPLICABLE DOCUMENTS
- **Statutory Baseline (`PUBLIC_DOMAIN_US_GOV`):** FDA 21 CFR 155.190 (Canned Tomatoes), 21 CFR 155.3 (Drained Weight), 21 CFR Part 113/114 (Thermal Processing), 7 CFR § 52.5161 (USDA Grade A), USDA AMS CID A-A-20079, USDA FDC, USDA FBG.
- **Knowing Food Standards:** `KAS-000`, `KAS-001`–`010`, `KTM-110`, `KTM-150`, `KTM-230`, `KTM-330`, `KTM-410`, `KTM-430`, `KHB`, `KQD`, `KFA`, `KCC`, `KNC`.

### 3. TECHNICAL REQUIREMENTS
3.1 **Composition & Firming Agent Guardrails:** Sound, mature red tomatoes, peeled, cored, diced to nominal $12.7\text{ mm}$ ($\frac{1}{2}\text{ in}$), packed in natural tomato juice.
- *Calcium Chloride / Calcium Salts (21 CFR 155.190(a)(2)(iii)):* Permitted as firming agent strictly $\le 0.08\%$ by weight of finished product (as calcium), declared on ingredient statement. Citric acid permitted solely to maintain $\text{pH} \le 4.30$.
- *Prohibited Additives:* Added sugars, high-fructose corn syrup, artificial colors, synthetic preservatives, and modified starches are strictly prohibited (`NOVA 1–2`, zero UPF markers).
3.2 **Physical, Chemical & Defect Allowables:**

| Parameter | Tolerance (`KFS-2100` Extension) | Statutory Baseline (`KF-S`) | Method |
| :--- | :--- | :--- | :--- |
| **Drained Weight Ratio (#10 Can)** | **$\ge 61.76\%$ ($\ge 63.0\text{ oz} / 102\text{ oz}$)** | $\ge 50.0\%$ ($51.0\text{ oz}$, 21 CFR 155.190(b)(2)) | `KTM-110` (No. 2 sieve, 2 min drain) |
| **Dice Integrity ($\frac{1}{2}\text{"}$ cube)** | $\ge 85\%$ intact cubes ($10\text{–}15\text{ mm}$); $< 15\%$ crushed/slivers | USDA Grade A ($\ge 90$ score) | `KTM-110` |
| **Natural Tomato Soluble Solids (Brix)** | **$5.0^\circ \text{ – } 6.5^\circ\text{ Brix}$** (juice fraction) | None | `KTM-150` (AOAC 932.12) |
| **Finished Equilibrium pH** | **$4.05 \text{ – } 4.30$** | $\le 4.60$ (acidified/acid food boundary) | `KTM-150` (AOAC 981.12) |
| **Howard Mold Count** | **$\le 15\%$ positive fields** | $\le 40\%$ (FDA CPG 585.890 defect action level) | `KTM-330` (AOAC 965.41) |
| **Commercial Sterility** | Pass ($35^\circ\text{C}/10\text{ d}$ & $55^\circ\text{C}/5\text{ d}$); zero flat-sour/swell | 21 CFR Part 113/114 | `KTM-330` |
| **Can Lining & Heavy Metals** | **BPA-NI (Non-Intentional)** acrylic/polyester enamel; $\text{Pb} \le 0.05\text{ ppm}$, $\text{Cd} \le 0.05\text{ ppm}$, $\text{Sn} \le 150\text{ ppm}$ | None for BPA-NI | `KTM-430`, `KTM-410` |
| **Clinical Facets (`-0001`, `-0003`)** | `low_sodium_fda = True`, `very_low_sodium_fda = True` ($\le 35\text{ mg}$/serving), `renal_potassium_known = True`, `is_ftl_candidate = False` (kill-step exempt) | Optional label fields | `KTM-230` |

**Drained-weight comparison.** Compare illustrative configurations using the case cost divided by measured drained pounds. Review net and drained weight on the same basis. Commercial price inputs are omitted.




### 4. QUALIFICATION & QA PROVISIONS
Requires `KQM` cannery qualification, approved `KFA` including BPA-NI lining certificate (`KTM-430`), and lot `KCC` reporting drained weight (`KTM-110`), Brix/pH (`KTM-150`), Howard Mold Count (`KTM-330`), and Big 9 allergen status (`KAS-000`).

### 5. PACKAGING, STORAGE & DIGITAL `KCC`
Hermetically sealed sanitary #10 cans (603 × 700), 6 per corrugated fiberboard case; `storage_profile_jsonb`: `ambient`, $50^\circ\text{F}\text{–}80^\circ\text{F}$, shelf life 730 days unopened (FoodKeeper: 5–7 days refrigerated in non-reactive container after opening).

### 6. ORDERING DATA
Specify exact item configuration and revision: **`KFS-2100-0001 Rev A`** (or **`KFS-2100-0003 Rev A`** for Clinical Class 1).

## 5.4 Full Publication-Grade Draft: KFS-3100 Rev A (Chicken Breast, Boneless/Skinless)

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KFS-3100`** | **Rev A** | Candidate baseline | Meat, Poultry & Seafood Technical Committee | `KAS-000`, `KTM-130`, `KTM-210`, `KTM-220`, `KTM-310`, `KPS-110`, `KPS-410`, `KPS-620` | SAE AMS / USDA IMPS + NAS Standard Item Table | `canonical_core.food_specifications` |

### 1. SCOPE & STANDARD ITEM CONFIGURATIONS (`KFS-3100-YYYY`)
1.1 **Scope:** Vendor-neutral identity, cut/trim geometry, retained-water and added-solution limits, defect AQLs, pathogen ceilings, and allergen controls for raw boneless, skinless chicken breast fillets (*Gallus gallus*, *pectoralis major*, tenderloin removed unless noted).
1.2 **Standard Item Configuration Table:**

| Standard Item ID | Portion & State | Retained Water / Added Solution (9 CFR 381) | Pack Configuration | Antibiotic / Diet Claim | Allergen Class (`KAS-000`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`KFS-3100-0001`** | **6.0 oz ($\pm 0.5\text{ oz}$) portion**, IQF | **$0\%$ retained water / $0\%$ added solution** (air-chilled or dry-verified) | **30.0 lb case** ($80 \times 6\text{ oz}$ exact count; $3/10\text{ lb}$ poly liners) | Standard USDA Grade A | Class 2 (`KF-B`, Big-9-free `KKQ-501`) |
| **`KFS-3100-0002`** | **6.0 oz ($\pm 0.5\text{ oz}$) portion**, IQF | **$\le 15.0\%$ added marinade/solution** (water, salt, sodium phosphates; declared per 9 CFR 381.169) | **30.0 lb case** ($80 \times 6\text{ oz}$ exact count; $3/10\text{ lb}$ liners) | Standard USDA Grade A | Class 2 (`KF-B`, zero soy/milk/wheat carriers) |
| **`KFS-3100-0003`** | **Random / Catch-Weight** ($6\text{–}9\text{ oz}$), Fresh | **$\le 4.0\%$ retained water** (declared per 9 CFR 381.66) | 40 lb nominal catch-weight CVP case (`is_catch_weight = true`) | Standard USDA Grade A | Class 0 (`KF-S`) |
| **`KFS-3100-0004`** | **6.0 oz ($\pm 0.35\text{ oz}$) portion**, IQF | **$0\%$ retained water / $0\%$ added solution** | **30.0 lb case** ($80 \times 6\text{ oz}$) | **NAE** (No Antibiotics Ever); Clinical Cardiac/Renal | **Class 1 (`KF-A`)** — Dedicated Big-9-Free Plant (`KKQ-510`) |

### 2. APPLICABLE DOCUMENTS
- **Statutory Baseline (`PUBLIC_DOMAIN_US_GOV`):** 9 CFR Part 381 (Poultry Products Inspection; § 381.66 Retained Water; § 381.169 Solution Labeling); USDA AMS Poultry CID A-A-20276; USDA FSIS *Salmonella*/*Campylobacter* Performance Standards; USDA Meat & Poultry Cooking Yields Release 2; USDA FDC.
- **Knowing Food Standards:** `KAS-000`, `KTM-130`, `KTM-210`, `KTM-220`, `KTM-230`, `KTM-310`, `KHB`, `KQD`, `KFA`, `KCC`, `KNC`.

### 3. TECHNICAL REQUIREMENTS
3.1 **Physical, Trim, Defect AQL & Retained-Water Allowables:**
- **Trim & Fat (`KTM-130`):** Skinless, boneless *pectoralis major* butterfly split into single fillets; surface trim fat $\le 3.0\text{ mm}$ thickness covering $\le 5\%$ of surface area; zero bloody tissue, bruising $> 12\text{ mm}$, or woody-breast score $\ge 2$ (severe woody breast rejected).
- **Bone & Cartilage Critical Defects (`KTM-130`):** X-ray bone detection ($100\%$ inline) + manual inspection; hard bone fragments $> 5\text{ mm}$ = **$0$ tolerance** (Critical `KNC`); cartilage $> 10\text{ mm}$ AQL $\le 1.0\%$.
- **Ice Glaze (`-0001`, `-0002`, `-0004`):** Protective surface glaze $\le 2.0\%$ excluded from declared net weight (verified by `KTM-220`).
- **Pathogen Ceilings (`KTM-310`):** Knowing Food tightens FSIS Category 1 ceilings: *Salmonella* spp. **$\le 5.0\%$** positive rolling 52-week plant prevalence (vs. FSIS $15.4\%$ parts standard) and **$0/25\text{ g}$** ($n=5$) lot-release testing for `-0004` Clinical Class 1; *Campylobacter* $\le 3.0\%$. Mandatory downstream cooking CCP to $\ge 165^\circ\text{F}$ (`KPS-110`/`KPS-410`).

**Usable-yield comparison.** For `KFS-3100-0001` and `KFS-3100-0002`, the draft proposes adjusting as-purchased weight for added solution and measured cook loss. Divide case cost by usable cooked pounds or by cooked protein pounds on a documented mass basis. Commercial price inputs are omitted.














### 4. QUALIFICATION & QA PROVISIONS
Active `KQM` establishment (USDA FSIS Establishment Number + `KKQ-501`/`KKQ-510`), approved `KFA`, and every-lot `KCC` carrying USDA Establishment ID, retained-water/solution % (`KTM-220`), X-ray bone-check pass log (`KTM-130`), pathogen screen (`KTM-310`), and Big 9 `AllergenState`.

### 5. PACKAGING, STORAGE & DIGITAL `KCC`
`storage_profile_jsonb`: `-0001`/`-0002`/`-0004` = `frozen` ($\le 0^\circ\text{F}$, shelf life 365 days); `-0003` = `refrigerated` ($28^\circ\text{F}\text{–}32^\circ\text{F}$ raw poultry zone, `handling_flags = ["raw_poultry", "tcs_food"]`, shelf life 7–10 days from pack). `fsma_204_jsonb`: `is_ftl_candidate = False`.

### 6. ORDERING DATA
Specify exact item configuration and revision: **`KFS-3100-0001 Rev A`** (0% solution) or **`KFS-3100-0004 Rev A`** (Clinical Class 1 NAE).

# WP-6 · Processes and kitchen qualifications

These process and qualification examples confer no site accreditation or authorization to prepare or serve a clinical diet.

## 6.1 Standardized 6-Block KPS Engineering Template & 40-Process Priority Catalog

Every `KPS-XXX` node in a computable `KRS` DAG must define six deterministic blocks:
1. **Permitted Input `KFS` Classes:** Material whitelist, physical state, and minimum incoming `AllergenState` / Pedigree Basis.
2. **Control Parameters & Tolerances:** Exact time-temperature curves, shear rates, pH, pressure, moisture targets, and calibration bounds.
3. **Equipment & Calibration Requirements (`KKQ`):** Hygienic surface finish ($R_a \le 0.8\,\mu\text{m}$), NIST-traceable sensors, physical isolation/zoning.
4. **Allergen, Micro & HACCP CCPs:** Dual-mode rules (FDA Food Code 2026 Commercial/Clinical vs. USDA FSIS Home), epitope modification flags, cross-contact gates.
5. **Output State & Yield/Retention Transform:** $Y_m$ moisture-loss factor, fat-uptake %, USDA `RetnCode` ($\text{TR}\%$), and output `KFS` state transition.
6. **In-Process `KTM` Verification & `KCC` Emission:** Mandatory analytical/physical release gates and signed `KCC` token structure.

**40-Process Priority Catalog (`KPS-XXX` ↔ `KKQ-XXX`):**
- *Cold-Chain & Prep (`001`–`099`):* `KPS-010` Cold-Chain Receiving (`KKQ-010`); `KPS-020` Controlled Thawing; `KPS-030` Produce Sanitizing Wash (`KKQ-030`); `KPS-040` Dry Storage Pest/Humidity Control.
- *Thermal Ops (`100`–`199`):* `KPS-110` Poach/Braise to 165°F; `KPS-120` Simmer/Sauce Reduction; `KPS-130` Steam-Jacketed Kettle Boiling; `KPS-140` Convection Roasting; `KPS-150` Deck/Rack Baking; `KPS-160` Combi-Steam Cooking; `KPS-170` Flat-Top Griddle Searing; `KPS-180` Sous-Vide ROP (`KKQ-180` — requires FDA variance).
- *Mechanical & Structural (`200`–`299`):* `KPS-210` Roller Milling (`KKQ-110`); `KPS-220` Mechanical Slicing/Dicing; `KPS-230` High-Shear Emulsification; `KPS-240` Dough Mixing & Gluten Development; `KPS-250` Pastry Lamination; `KPS-260` Cryo-Milling/Grinding.
- *Chemical & Biochemical (`300`–`399`):* `KPS-310` Yeast Fermentation/Proofing; `KPS-320` Enzymatic Hydrolysis (`KKQ-320`); `KPS-330` Acidification/Pickling (`KKQ-330`); `KPS-340` Brining/Curing (`KKQ-340`); `KPS-350` Renal Vegetable Potassium Leaching.
- *High-Risk Thermal & Kill-Step (`400`–`499`):* **`KPS-410` Deep-Fry, Dedicated Oil (`KKQ-410`)**; `KPS-420` Flour 5-Log Heat Treatment (`KKQ-420`); `KPS-430` HTST Pasteurization (`KKQ-430`); `KPS-440` Retort Sterilization (`KKQ-440`); `KPS-450` Dehydration/Spray-Drying (`KKQ-450`).
- *Allergen & Sanitation (`500`–`599`):* **`KPS-501` Allergen Changeover & Line Clearance (`KKQ-501`)**; `KPS-510` Dedicated Allergen-Free Facility Zoning (`KKQ-510`); `KPS-520` Airborne Dust Positive-Pressure Control (`KKQ-520`); `KPS-530` Dedicated Utensil/Color-Code Segregation.
- *Clinical Texture & Holding (`600`–`699`):* `KPS-610` Thickened Liquid Prep IDDSI Levels 1–3 (`KKQ-610`); **`KPS-620` Purée to IDDSI Level 4 (`KKQ-620`)**; `KPS-625` Minced & Moist IDDSI Level 5 (`KKQ-625`); `KPS-630` Two-Stage Blast Cooling (`KKQ-630`); `KPS-640` Hot Holding ($\ge 135^\circ\text{F}$); `KPS-650` Cold Holding ($\le 41^\circ\text{F}$); `KPS-660` Clinical Reheating ($\ge 165^\circ\text{F}/15\text{ s}$).
- *Packaging & Verification (`700`–`799`):* `KPS-710` GS1 Digital Link Serialization; `KPS-720` Inline X-Ray/Metal Detection (`KKQ-720`).

## 6.2 Full Draft Pair 1: KPS-410 Rev A & KKQ-410 Rev A (Deep-Fry, Dedicated Allergen-Safe Oil)

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KPS-410` / `KKQ-410`** | **Rev A** | Candidate baseline | Special Processes & Thermal Ops Committee | `KFS-5100`, `KFS-3100`, `KAS-000`, `KAS-001`, `KAS-010`, `KTM-140`, `KTM-420`, `KTM-700`, `KTM-710` | Boeing BAC 5602 / SAE AMS 2750 Pyrometry + PRI NADCAP | `canonical_core.process_specifications` |

### `KPS-410 Rev A` — Process Specification
1. **Permitted Inputs:** Frying oil conforming strictly to `KFS-5100` (High-Oleic Sunflower or Canola, smoke point $\ge 440^\circ\text{F} / 227^\circ\text{C}$, `KAS-001` Peanut/Soy/Gluten `VERIFIED_FREE_FROM`; **peanut oil and unrefined nut/sesame oils strictly prohibited**); input foods verified free of excluded allergens (`KAS-001` peanut, `KAS-002` milk, `KAS-003` egg, `KAS-008/009` fish/shellfish, `KAS-010` gluten per vat dedication scope).
2. **Control Parameters & Thermal Uniformity (SAE AMS 2750 Analog):**
   - Operating oil temperature: **$350^\circ\text{F} \pm 5^\circ\text{F}$ ($177^\circ\text{C} \pm 3^\circ\text{C}$)**; maximum excursion ceiling $375^\circ\text{F}$ ($191^\circ\text{C}$) to suppress acrylamide formation (`KTM-420`) and thermal oil degradation.
   - Recovery time: Vat must recover to $\ge 340^\circ\text{F}$ within $90\text{ s}$ of basket drop (max food-to-oil load ratio $\le 1:8$ by weight).
   - Pyrometry: Fixed RTD/thermocouple calibrated semi-annually to NIST-traceable reference ($\pm 2.0^\circ\text{F}$); System Accuracy Test (SAT) weekly against handheld calibrated thermocouple.
3. **Physical Isolation, Splash Zoning & Basket Segregation:**
   - Dedicated vat permanently placarded with locked allergen scope (e.g., *"DEDICATED GLUTEN-FREE / BIG-9-FREE FRYER — KKQ-410"*).
   - Minimum **$45\text{ cm}$ ($18\text{ in}$) stainless steel non-porous splash barrier** separating dedicated vat from adjacent non-dedicated fryers, with dedicated grease-hood baffle zone (no shared drip trough overhanging the dedicated vat).
   - Fry baskets, skimmers, tongs, and oil-filtration pumps shall be permanently color-coded (e.g., purple handle/frame), stored in a dedicated sanitary rack, and **never** interchanged with shared vats.
4. **Oil Quality, Filtration & Discard Ceilings (`KTM-140` / `KTM-420`):**
   - Daily closed-loop filtration through dedicated filter pad/machine (`KKQ-410` dedicated).
   - Hard Oil Discard Limits: **Total Polar Materials (TPM) $\ge 24.0\%$**, Free Fatty Acids (FFA) $\ge 1.0\%$ (as oleic acid), Peroxide Value $\ge 10\text{ meq/kg}$, or visible smoking/foaming at $350^\circ\text{F}$. Boil-out and `KTM-710` swab required upon any oil change.
5. **Yield, Oil-Uptake & Allergen Epitope Transform:**
   - Standard moisture yield $Y_m = 0.72\text{–}0.85$ (food-dependent); lipid uptake $+6\%\text{–}14\%$ (`KHB` table); triggers `epitope_altered = TRUE` (high-heat Maillard/lipid encapsulation), requiring `KTM-701` LC-MS/MS for any confirmatory allergen test.
   - Internal cooking CCP: Poultry $\ge 165^\circ\text{F}$ ($74^\circ\text{C}$); fish $\ge 145^\circ\text{F}/15\text{ s}$ (FDA Food Code 2026).
6. **In-Process Verification & `KFA`:** Daily TPM meter log (`KTM-140`), per-shift thermocouple SAT check, weekly `KTM-700`/`KTM-715` oil-sample screening for excluded allergens ($<\text{LOQ}$). `KFA` requires 3 consecutive production shifts demonstrating thermal uniformity, TPM stability, and zero allergen cross-contact across oil and finished output.

### `KKQ-410 Rev A` — Facility / Kitchen Qualification Checklist (NADCAP Audit Gate)
1. **Physical Audit:** Verify dedicated vat serial number, $\ge 18\text{ in}$ splash guard, overhead hood drip isolation, dedicated color-coded baskets/skimmers, and dedicated oil-filtration cart.
2. **Calibration Audit:** Verify NIST-traceable calibration certificates ($\le 6$ months) for fryer RTD, handheld probe, and handheld TPM sensor.
3. **Analytical & `KFA` Audit:** Verify passing `KFA` package, incoming `KFS-5100` `KCC` records, and negative `KTM-700`/`KTM-715` oil test logs.
4. **Operator Competency:** Written + practical check of 100% assigned fry cooks on zero-cross-transfer rules and `KNC` oil-contamination lockout (if a single non-conforming item drops into the vat, entire oil charge is condemned, boiled out via `KPS-501`, and swab-cleared via `KTM-710`).

## 6.3 Full Draft Pair 2: KPS-501 Rev A & KKQ-501 Rev A (Allergen Changeover & Line Clearance)

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KPS-501` / `KKQ-501`** | **Rev A** | Candidate baseline | Special Processes & Sanitation Committee | `KAS-000`, `KTM-700`–`720`, `KFA`, `KCC`, `KNC` | Boeing BAC 5000-Series + D1-4426 / PRI NADCAP | `canonical_core.changeover_clearances` |

### `KPS-501 Rev A` — Process Specification
1. **Scope & Special Process Designation:** Deterministic transition of shared food-contact equipment or kitchen stations from Allergen-Containing State ($S_A$) to Verified Allergen-Free State ($S_B$) for `KAS-000` Class 2 (or re-dedicated Class 1) runs. Visual inspection alone is non-compliant.
2. **Three Process Execution Types:**
   - **Type I — Wet CIP / COP (Aqueous Manufacturing):**
     1. *100% Line Clearance:* Remove all outgoing allergen raw materials, WIP, scoops, and packaging film/labels.
     2. *Teardown & Gross Scrape:* Disassemble valves, gaskets, nozzles, O-rings for COP scrubbing.
     3. *Tepid Pre-Rinse Guardrail:* Potable water strictly **$95^\circ\text{F}\text{–}115^\circ\text{F}$ ($35^\circ\text{C}\text{–}46^\circ\text{C}$)** until effluent runs clear. **Water $> 135^\circ\text{F}$ is prohibited during pre-rinse** to prevent thermal protein denaturation/baking onto stainless steel.
     4. *Detergent Wash:* Validated chlorinated-alkaline or protease-enzymatic detergent at $145^\circ\text{F}\text{–}165^\circ\text{F}$ ($120^\circ\text{F}\text{–}135^\circ\text{F}$ enzymatic), turbulent velocity **$\ge 1.5\text{ m/s}$ ($5\text{ ft/s}$)**, verified conductivity, $\ge 20\text{–}30\text{ min}$.
     5. *Potable Post-Rinse:* Flush until conductivity matches source water and pH is within $\pm 0.5$.
     6. *Sanitize & Dry:* FDA Food Code 2026 / EPA food-contact sanitizer; controlled drying prior to gloved reassembly.
   - **Type II — Dry Cleaning & Validated Flush-Batch Purge (Low-Moisture Mills, Dry Blenders, Chocolate):**
     1. *100% Clearance & Dust Isolation:* Positive-pressure zoning or physical barriers within $6\text{ m}$; **compressed air blow-down strictly prohibited**.
     2. *Mechanical Dry Scrape & HEPA Class H Vacuum:* Color-coded dedicated brushes/scrapers and certified **HEPA Class H** vacuum ($99.995\%$ at $0.3\,\mu\text{m}$).
     3. *Validated Flush-Batch Purge:* Run allergen-free inert carrier (`KFS`-verified flour, sugar, salt, or cocoa butter) at **$\ge 2.0\times$ equipment dead-volume hold-up mass**; divert 100% of purge batch to quarantined allergen-bearing rework/waste (never into $S_B$ lot); confirm final purge tail $<\text{LOQ}$ via `KTM-700`/`701`.
   - **Type III — Commercial & Clinical Kitchen Turnover (FDA Food Code 2026):**
     1. Clear prep table/station completely; remove open containers within $2\text{ m}$ splash radius.
     2. Disassemble slicers/mixers/blenders; wash in 3-compartment sink ($\ge 110^\circ\text{F}$ protease/alkaline wash, clear rinse, EPA sanitizer) or NSF high-temp warewasher ($\ge 180^\circ\text{F}$ final rinse achieving $\ge 160^\circ\text{F}$ utensil surface).
     3. Use dedicated color-coded allergen-safe cutting boards (zero deep knife grooves), utensils, fresh gloves, and clean apron; verify via Gate 1 + Gate 2 (`KTM-710`).
3. **Mandatory Inspection Gates & 3-Cycle `KFA` Qualification:**
   - **3-Cycle Worst-Case `KFA`:** Must pass **3 consecutive worst-case changeovers** (stickiest/highest-protein outgoing allergen matrix to most sensitive incoming allergen-free run) across all three gates before `KKQ-501` issuance.
   - **Gate 1 (Visual):** $\ge 1,000\text{ lux}$ calibrated white light + borescope on manifolds; zero residue, oil sheen, or powder film.
   - **Gate 2 (Swab/Rinse — `KTM-710`):** 5–10 worst-case sites + final rinse; **100% non-detect ($<\text{LOQ}$)**; ATP alone non-compliant.
   - **Gate 3 (First-Out Product — `KTM-700`/`701`/`720`):** First-out, mid-run, and tail units 100% below `KAS` Action Level ($<\text{LOQ}$ for Class 1).
4. **Dual-Signature Release, `KCC` Clearance Token & `KNC` Lockout:** Requires independent sign-off by (1) Sanitation Lead and (2) Independent QA / RD Officer emitting a signed JSON-LD `KCC` Changeover Clearance Token. Any single gate failure opens a Critical `KNC`, locks line start, quarantines product, and forces full re-clean from Step 2. Re-validation required annually or upon equipment, chemistry, or allergen change.

### `KKQ-501 Rev A` — Facility / Kitchen Qualification Checklist
1. Verify 3-A/EHEDG hygienic surface finish ($R_a \le 0.8\,\mu\text{m}$), zero unsealed dead legs, and current NIST calibration on CIP temp ($\pm 1.0^\circ\text{F}$), flow ($\pm 2\%$), and conductivity sensors.
2. Audit written Allergen Run-Sequencing Schedule (allergen-free first, allergen-bearing last) and HEPA Class H certification (Type II).
3. Audit 3-cycle worst-case `KFA` analytical reports from ISO 17025 lab (`KTM-710` + `KTM-700`/`701`).
4. Verify dual-signature digital `KCC` token logging and automated `KNC` quarantine lockouts in plant/kitchen MES.

## 6.4 Full Draft Pair 3: KPS-620 Rev A & KKQ-620 Rev A (Purée to IDDSI Level 4)

| Document ID | Revision | Status | Governing Technical Committee | Paired Docs | Aerospace Analog | Schema Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`KPS-620` / `KKQ-620`** | **Rev A** | Candidate baseline | Clinical Nutrition & Dysphagia Safety Committee | `KFS-3100`, `KFS-2100`, `KFS-9300`, `KAS-000`, `KPS-501`, `KTM-160`, `KTM-710` | Safety-Critical Clinical Assembly Process + PRI NADCAP | `canonical_core.process_specifications` |

### `KPS-620 Rev A` — Process Specification (IDDSI Level 4 — Pureed / Extremely Thick)
1. **Permitted Inputs & Pre-Conditioning:** Fully cooked meats/poultry (`KFS-3100` cooked $\ge 165^\circ\text{F}$), tender cooked vegetables (`KFS-2100`), or starches, plus nutrient-dense hydrating liquids (low-sodium stock `KFS-7100`, milk/cream, or oil `KFS-5100`) and optional xanthan-based clinical thickener (`KFS-9300`). **Strict Prohibition:** Never hydrate clinical purées with plain water beyond $10\%$ of batch mass; plain-water dilution causes severe caloric/protein malnutrition in senior-living and hospital dysphagia populations.
2. **Shear, Blending & Equipment Controls:**
   - Equipment: Commercial vertical cutter-mixer (VCM, e.g., Robot Coupe Blixer) or high-shear commercial blender with sharp, nick-free stainless steel S-blades ($R_a \le 0.8\,\mu\text{m}$), minimum tip speed $\ge 15\text{ m/s}$ ($1,800\text{–}3,500\text{ RPM}$), and integrated lid wiper.
   - Blend in 2 stages: (a) dry-mince cooked solids $30\text{–}45\text{ s}$ until fine uniform crumb, scrape bowl; (b) stream heated nutrient-dense hydrating liquid ($\ge 165^\circ\text{F}$) at controlled ratio ($25\text{–}45\%$ of cooked solid mass) and shear $90\text{–}150\text{ s}$ until completely smooth, lump-free, cohesive mass. Pass through $1.5\text{ mm}$ chinois/mesh if fibrous skins/seeds were present.
   - **Allergen Isolation:** Dedicated allergen-safe blender pitcher/blade assembly (color-coded) OR full `KPS-501` Type III disassembly + `KTM-710` swab clearance prior to allergen-free clinical runs.
3. **Texture verification.** The proposal calls for assessment at service temperature and after holding. Refer to the IDDSI Standard and its authorized testing methods for the operative criteria. Local clinical review is required.





4. **Nutrient Density Preservation & FDA Food Code 2026 Thermal CCPs:**
   - **Nutrient Density Floor:** Final Level 4 protein purée must retain **$\ge 80\%$ of undiluted protein density** (target $\ge 12\text{ g}$ protein and $\ge 160\text{ kcal}$ per $100\text{ g}$ meat/poultry purée via fortification with stock/oil/cream rather than water).
   - **Thermal CCPs (FDA Food Code 2026):** Pureeing exposes massive surface area to contamination. Hot purée must exit blender $\ge 145^\circ\text{F}$ and hold **$\ge 135^\circ\text{F}$** (discard after $4\text{ h}$); if chilled for later service, execute mandatory **Two-Stage Blast Cooling (`KPS-630`)** ($135^\circ\text{F} \rightarrow 70^\circ\text{F}$ within $2\text{ h}$; $70^\circ\text{F} \rightarrow \le 41^\circ\text{F}$ within additional $4\text{ h}$, total $\le 6\text{ h}$) in shallow $\le 2\text{ in}$ pans; reheat to **$\ge 165^\circ\text{F}$ for $15\text{ s}$** within $2\text{ h}$.
5. **Yield, `KFA` & `KCC`:** Batch yield $Y_m = 1.25\text{–}1.45$ (hydration addition); `KRS` recalculates diluted/fortified per-serving nutrition and allergen concentration. `KFA` requires 3 consecutive batches across protein, vegetable, and starch matrices passing all four `KTM-160` gates, micro verification (*Listeria monocytogenes* Negative/25 g, APC $\le 10,000\text{ CFU/g}$), and Registered Dietitian (RD) sign-off.

### `KKQ-620 Rev A` — Clinical Kitchen Qualification Checklist
1. Inspect commercial VCM/Blixer blades (zero nicks/chipped seals), dedicated allergen-safe pitcher/blade set, and NIST-calibrated stem thermocouples ($\pm 1.0^\circ\text{F}$).
2. Verify availability of standardized IDDSI testing forks/spoons and laminated `KTM-160` visual pass/fail cards at the trayline pass.
3. Audit 3-batch `KFA` logs signed by a licensed Registered Dietitian (RD) and Speech-Language Pathologist (SLP) verifying zero syneresis at $t=0$ and $t=30\text{ min}$, nutrient-density fortification compliance, and 2-stage cooling logs (`KPS-630`).
4. Verify kitchen staff practical exam (100% of dysphagia prep cooks execute Fork Drip & Spoon Tilt correctly and demonstrate `KNC` rejection of runny/lump-containing batches).

# WP-7 · Conformity records and digital schemas

The templates, code and worked records illustrate a proposed data model. Status fields, signatures, assays and qualifications are examples.

## 7.1 Operational Templates & Lifecycle State Machines (KQP, KQM, KFA, KCC, KNC)

### 1. Lifecycle State Machines

```text
KQP (Qualified Products List — Commercial SKU ↔ KFS-XXXX-YYYY):
  APPLICANT ──[KFA Approved + Active KQM + KQD Met]──► ACTIVE_QUALIFIED
       │                                                     │
       │                                     [Recall / Drift / Critical KNC /
       │                                      Expired KQM / Surveillance Miss]
       │                                                     ▼
       └──────────────────────────────────────────────► SUSPENDED_HOLD
                                                             │
                          [CAPA Verified + KNC Closed + Re-Test] ──► ACTIVE_QUALIFIED
                          [Failed CAPA / Discontinued / >90d]    ──► REVOKED_OBSOLETE

KQM (Qualified Manufacturers List — Facility/Kitchen ↔ KKQ-XXX):
  CANDIDATE ──[On-Site KKQ Audit + 3-Cycle KFA Pass]──► ACCREDITED (12-mo cycle)
       │                                                     │
       │                                  [Audit Major Finding / Critical KNC]
       │                                                     ▼
       └──────────────────────────────────────────────► PROBATION_SUSPENDED ──► REVOKED

KNC (Nonconformance Report — Quarantine & Cascade):
  OPEN_QUARANTINE (Auto-downgrades linked KCC/KQP/KRS)
       │
       ├──► ROOT_CAUSE_INVESTIGATION (Mandatory <72h for Critical Safety)
       │         │
       │         ▼
       ├──► MRB_DISPOSITION (Scrap | Rework + Re-Test | Downgrade Class | Use-As-Is*)
       │       *HARD INVARIANT: "Use-As-Is" STRICTLY PROHIBITED for any KAS/Pathogen breach!
       │         │
       │         ▼
       └──► CAPA_VERIFIED ──► CLOSED_ARCHIVED (Non-delete audit record)
```

### 2. Mandatory Conformity Artifact Templates
- **`KQP` Public Lookup Record:** `kqp_id`, `canonical_product_id`, `gtin_14`, `mfr_item_number`, `kfs_item_id` (e.g., `KFS-3100-0001 Rev A`), `conformance_type` (`EXACT` | `EQUIVALENT_WITH_VARIANCE` | `ATTESTED`), `variance_notes`, `kqm_id`, `kqd_id`, `kfa_id`, `pedigree_basis`, `allergen_class`, `status`, `last_surveillance_date`, `next_audit_due`.
- **`KQM` Facility / Kitchen Record:** `kqm_id`, `gln`, `usda_est_or_fda_ffr`, `facility_name`, `facility_mode` (`MANUFACTURING_PLANT` | `CO_PACKER` | `COMMERCIAL_KITCHEN` | `CLINICAL_KITCHEN`), `active_kkq_scopes[]` (e.g., `["KKQ-501", "KKQ-620"]`), `audit_tier` (`NADCAP_TIER_1_ANNUAL` | `TIER_2_BIANNUAL`), `status`, `accreditation_expiry`.
- **`KFA` (First Article Report — AS9102-Modeled 3-Form Package):**
  - **Form 1 (Part / Item Accountability):** `kfa_id`, `kfs_item_id`, `kfs_revision`, `gtin_14`, `mfr_item_number`, `kqm_id`, `lot_number`, `production_date`, `fair_type` (`FULL_INITIAL` | `DELTA_REFORMULATION` | `DELTA_LINE_CHANGE`), `qa_signoff`, `rd_or_auditor_signoff`.
  - **Form 2 (Sub-Ingredient, `KAS` Allergen & Special Process Accountability):** Complete `formulation_ingredient_edges` BOM linking every sub-ingredient to its upstream `KFS`/`KCC`, declared six-state `AllergenState` per `KAS-001`–`015`, and every executed special process `KPS-XXX` bound to its active `KKQ-XXX` certificate and `KPS-501` 3-cycle validation report.
  - **Form 3 (Characteristic Accountability):** Row-by-row engineering verification of every `KFS` §3 requirement: Spec Nominal & Tolerance, Actual Measured Result, `KTM-XXX` Method ID, ISO 17025 Lab Accreditation ID, Atwater Reconciliation ($\Delta \le 20\%$), `PASS`/`FAIL` status, and linked `KNC` ID if any deviation occurred.
- **`KCC` (Certificate of Conformance & Lot Analysis):** Emitted per lot shipment or `KPS-501` changeover clearance; carries `kcc_id`, `gs1_digital_link_uri`, `kfs_item_id`, `kqp_id`, `kqm_id`, `lot_code`, `best_by_date`, `pedigree_basis`, `allergen_states_jsonb`, `analytical_results[]` (with `KTM` ID, LOQ, spike recovery, conversion factor), `nutrition_jsonb`, `evidence_artifact_sha256`, `license_tier`, and cryptographic dual-signature block.
- **`KNC` (Nonconformance Report):** Severity classes: **Class I — Critical Safety/Allergen** (allergen ceiling breach, failed `KTM-710` swab, pathogen positive, recall match, silent reformulation — triggers immediate automatic `KQP` hold and `KRS` downgrade to `UNKNOWN` or `MAY_CONTAIN_SHARED_EQUIPMENT` within 5 minutes); **Class II — Major Functional** (drained weight, protein/rheology, Atwater >20%, IDDSI syneresis failure — blocks `KCC` release); **Class III — Minor Cosmetic** (packaging scuff, non-safety label print defect). **MRB Invariant:** Disposition `USE_AS_IS` is programmatically blocked in the database whenever `severity = 'CRITICAL_SAFETY_ALLERGEN'`.

## 7.2 Machine-Readable Digital Architecture (JSON-LD & PostgreSQL 16 canonical_core)

### A. JSON-LD Schema 1: `KFS-3100-0001 Rev A` Standard Item Specification
```json
{
  "@context": {
    "@vocab": "urn:example:stack3:namespace:spec/v1#",
    "foodon": "http://purl.obolibrary.org/obo/FOODON_",
    "ucum": "http://unitsofmeasure.org/"
  },
  "@type": "FoodStandardItemSpecification",
  "@id": "https://knowingfood.org/specs/stack3/review-23f51229/kfs-3100-0001",
  "materialSpecId": "KFS-3100",
  "standardItemId": "KFS-3100-0001",
  "revision": "A",
  "status": "ILLUSTRATIVE_DRAFT",
  "title": "Chicken Breast, Boneless/Skinless, 6 oz Portion, IQF, 0% Retained Water/Solution",
  "parentIngredientNode": "ingredient_nodes:chicken_breast_boneless_skinless_raw",
  "foodonUri": "foodon:00001283",
  "specTier": "TIER_1_STRICT_COMMODITY",
  "pedigreeBasis": "KF-B",
  "allergenControlClass": 2,
  "licenseTier": "PUBLIC_DOMAIN_US_GOV",
  "publicDomainAnchors": [
    "9 CFR 381.66",
    "9 CFR 381.169",
    "USDA AMS CID A-A-20276",
    "USDA_COOKING_YIELDS_R2"
  ],
  "packagingHierarchy": {
    "casePack": "3/10 LB",
    "portionCountPerCase": 80,
    "portionNetWeight": { "value": 170.1, "uom": "g", "tolerancePlusMinus": 14.17 },
    "caseNetWeight": { "value": 13607.77, "uom": "g" },
    "isCatchWeight": false
  },
  "technicalAllowables": {
    "retainedWaterPctMax": 0.0,
    "addedSolutionPctMax": 0.0,
    "iceGlazePctMax": 2.0,
    "rawProteinPctMin": 21.5,
    "rawSodiumMgPer100gMax": 85.0,
    "hardBoneGt5mmMaxCount": 0,
    "salmonellaPlantPrevalencePctMax": 5.0
  },
  "requiredAllergenProfile": {
    "peanuts": { "kasId": "KAS-001", "requiredState": "VERIFIED_FREE_FROM", "tier": 2 },
    "milk": { "kasId": "KAS-002", "requiredState": "VERIFIED_FREE_FROM", "tier": 2 },
    "eggs": { "kasId": "KAS-003", "requiredState": "VERIFIED_FREE_FROM", "tier": 2 },
    "wheat": { "kasId": "KAS-006", "requiredState": "VERIFIED_FREE_FROM", "tier": 2 },
    "soybeans": { "kasId": "KAS-007", "requiredState": "VERIFIED_FREE_FROM", "tier": 2 },
    "gluten": { "kasId": "KAS-010", "requiredState": "VERIFIED_FREE_FROM", "ceilingPpm": 20.0 }
  },
  "requiredTestMethods": ["KTM-130", "KTM-210", "KTM-220", "KTM-230", "KTM-310"],
  "requiredManufacturerQualification": ["KKQ-501"],
  "storageProfile": { "zone": "frozen", "tempMaxF": 0, "shelfLifeDays": 365, "handlingFlags": ["raw_poultry", "tcs_food"] },
  "fsma204": { "isFtlCandidate": false }
}
```

### B. JSON-LD Schema 2: `KCC` Lot Certificate of Conformance & Analytical Release (eCoA)
**Illustrative certificate structure.** A sample lot certificate associates a lot and formulation with a proposed specification revision, analytical results, evidence and reviewer roles. No lot, signer, certificate, free-from claim or laboratory result is released by this example.

```json
{"example":true,"type":"CertificateOfConformance","candidateSpec":"KFS-3100-0004","evidence":null,"qualification":null,"reviewers":[]}
```

























































### C. JSON-LD Schema 3: Worked `KRS-001` Computable Recipe DAG (Clinical Allergen-Safe IDDSI Level 4 Chicken & Tomato Purée)
*Demonstrates exact mass-conserved moisture concentration math, weakest-link pedigree, `KPS-501` clearance token binding, and fail-closed compilation:*
```json
{
  "@context": "urn:example:stack3:namespace:krs/v1#",
  "@type": "RecipeSpecificationDAG",
  "@id": "https://knowingfood.org/specs/stack3/review-23f51229/krs-001",
  "krsId": "KRS-001",
  "title": "Clinical Allergen-Safe Pureed Chicken with Reduced Tomato Sauce (IDDSI Level 4)",
  "kitchenMode": "commercial",
  "targetAllergenClass": 1,
  "targetPedigreeBasis": "KF-A",
  "referenceServingMassKg": 0.200,
  "nodes": [
    {
      "nodeId": "N1_CHICKEN",
      "type": "KFS_INPUT",
      "specRef": "KFS-3100-0004 Rev A",
      "kccRef": "EXAMPLE-CERTIFICATE",
      "inputMassKg": 1.4667,
      "pedigreeBasis": "KF-A",
      "allergenBoundsPpm": { "peanuts": 0.50 },
      "allergenStates": { "peanuts": "VERIFIED_FREE_FROM", "gluten": "VERIFIED_FREE_FROM" }
    },
    {
      "nodeId": "N2_TOMATO",
      "type": "KFS_INPUT",
      "specRef": "KFS-2100-0003 Rev A",
      "kccRef": "EXAMPLE-CERTIFICATE",
      "inputMassKg": 1.1111,
      "pedigreeBasis": "KF-A",
      "allergenBoundsPpm": { "peanuts": 0.80 },
      "allergenStates": { "peanuts": "VERIFIED_FREE_FROM", "gluten": "VERIFIED_FREE_FROM" }
    },
    {
      "nodeId": "N3_OIL",
      "type": "KFS_INPUT",
      "specRef": "KFS-5100-0001 Rev A",
      "kccRef": "EXAMPLE-CERTIFICATE",
      "inputMassKg": 0.1000,
      "pedigreeBasis": "KF-A",
      "allergenBoundsPpm": { "peanuts": 0.20 },
      "allergenStates": { "peanuts": "VERIFIED_FREE_FROM", "gluten": "VERIFIED_FREE_FROM" }
    },
    {
      "nodeId": "P1_POACH",
      "type": "KPS_OPERATOR",
      "processRef": "KPS-110 Rev A",
      "yieldFactorYm": 0.75,
      "outputMassKg": 1.1000,
      "moistureConcentrationMath": {
        "peanutsPpmIn": 0.50,
        "peanutsPpmOut": 0.6667,
        "formula": "0.50 / 0.75 = 0.6667 ppm"
      },
      "ccp": { "minInternalTempF": 165, "citation": "FDA Food Code 2026 §3-401.11" },
      "usdaRetnCode": "2801"
    },
    {
      "nodeId": "P2_REDUCE",
      "type": "KPS_OPERATOR",
      "processRef": "KPS-120 Rev A",
      "yieldFactorYm": 0.72,
      "outputMassKg": 0.8000,
      "moistureConcentrationMath": {
        "peanutsPpmIn": 0.80,
        "peanutsPpmOut": 1.1111,
        "formula": "0.80 / 0.72 = 1.1111 ppm"
      }
    },
    {
      "nodeId": "P3_PUREE_IDDSI4",
      "type": "KPS_OPERATOR",
      "processRef": "KPS-620 Rev A",
      "requiredKkq": "KKQ-620",
      "changeoverClearanceKcc": {
        "processRef": "KPS-501 Rev A",
        "kccTokenId": "EXAMPLE-CLEARANCE",
        "ktm710SwabStatus": "NON_DETECT_LT_LOQ",
        "status": "ACTIVE_UNEXPIRED"
      },
      "outputMassKg": 2.0000,
      "portions": 10,
      "ktm160Gates": { "forkDrip": "PASS", "spoonTilt": "PASS", "forkPressure": "PASS", "syneresis30Min": "ZERO_LIQUID" }
    }
  ],
  "edges": [
    { "from": "N1_CHICKEN", "to": "P1_POACH" },
    { "from": "N2_TOMATO", "to": "P2_REDUCE" },
    { "from": "P1_POACH", "to": "P3_PUREE_IDDSI4" },
    { "from": "P2_REDUCE", "to": "P3_PUREE_IDDSI4" },
    { "from": "N3_OIL", "to": "P3_PUREE_IDDSI4" }
  ],
  "compiledOutputVerification": {
    "compiledPedigreeBasis": "KF-A",
    "peanutDoseMathPer200gServing": {
      "chickenMg": 0.0733,
      "reducedTomatoMg": 0.0889,
      "oilMg": 0.0020,
      "totalMgPerServing": 0.1642,
      "effectiveFinishedPpm": 0.8210,
      "kas001Tier1RfdMg": 0.20,
      "kas001Tier1ActionLevelPpm": 1.00,
      "verdict": "PASS_CLASS_1_VERIFIED_FREE_FROM"
    },
    "failClosedCheck": "If changeoverClearanceKcc expires or KNC opens -> override peanuts to MAY_CONTAIN_SHARED_EQUIPMENT and block release."
  }
}
```
*Verification of Mass-Conserved Serving Math:* Per $0.200\text{ kg}$ ($200\text{ g}$, $1/10\text{th}$ of the $2.000\text{ kg}$ finished batch):
- **Chicken (`N1_CHICKEN` → `P1_POACH`):** $1.4667\text{ kg raw} \times 0.50\text{ mg/kg} = 0.7334\text{ mg}$ batch total $\div 10 = \mathbf{0.0733\text{ mg/serving}}$ (equivalently $0.110\text{ kg cooked} \times 0.6667\text{ ppm} = 0.0733\text{ mg}$).
- **Tomato (`N2_TOMATO` → `P2_REDUCE`):** $1.1111\text{ kg raw} \times 0.80\text{ mg/kg} = 0.8889\text{ mg}$ batch total $\div 10 = \mathbf{0.0889\text{ mg/serving}}$ (equivalently $0.080\text{ kg reduced} \times 1.1111\text{ ppm} = 0.0889\text{ mg}$).
- **Oil (`N3_OIL`):** $0.1000\text{ kg} \times 0.20\text{ mg/kg} = 0.0200\text{ mg}$ batch total $\div 10 = \mathbf{0.0020\text{ mg/serving}}$.
- **Total per $200\text{ g}$ Serving:** $0.0733 + 0.0889 + 0.0020 = \mathbf{0.1642\text{ mg}}$ ($0.8210\text{ ppm}$ finished) $\le 0.20\text{ mg}$ Tier 1 RfD ($1.00\text{ ppm}$ Action Level) $\implies$ **PASS Class 1**.

---

### D. PostgreSQL 16 `canonical_core` Relational + JSONB DDL Outline

Preserves non-delete audit discipline, clean-room `license_tier` firewall, fail-closed six-state `allergen_state_enum`, and direct integration with existing `ingredient_nodes`, `canonical_products`, `allergen_assessments`, and `evidence_artifacts`:

```sql
-- Shared Enums (strictly preserving KnownFood.org invariants)
CREATE TYPE canonical_core.license_tier_enum AS ENUM (
  'PUBLIC_DOMAIN_US_GOV', 'PUBLIC_FACTUAL_CLEAN',
  'BRAND_CONTRIBUTED_COMMERCIAL', 'ODBL_SHARE_ALIKE_ISOLATED'
);
CREATE TYPE canonical_core.allergen_state_enum AS ENUM (
  'CONTAINS', 'MAY_CONTAIN_SHARED_EQUIPMENT', 'MAY_CONTAIN_SHARED_FACILITY',
  'NOT_INTENTIONALLY_INCLUDED', 'VERIFIED_FREE_FROM', 'UNKNOWN'
);
CREATE TYPE canonical_core.pedigree_basis_enum AS ENUM ('KF-A', 'KF-B', 'KF-S', 'KF-U');
CREATE TYPE canonical_core.spec_conformance_enum AS ENUM ('EXACT', 'EQUIVALENT_WITH_VARIANCE', 'ATTESTED');

-- 1. Food Material & Standard Item Specifications (KFS-XXXX & KFS-XXXX-YYYY)
CREATE TABLE canonical_core.food_specifications (
  spec_uuid           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  kfs_material_id     TEXT NOT NULL,               -- e.g. 'KFS-3100'
  kfs_item_id         TEXT NOT NULL,               -- e.g. 'KFS-3100-0001'
  revision            TEXT NOT NULL,               -- e.g. 'A'
  status              TEXT NOT NULL CHECK (status IN ('DRAFT','ACTIVE','SUPERSEDED_BY','CANCELLED_INACTIVE')),
  ingredient_node_id  UUID NOT NULL REFERENCES canonical_core.ingredient_nodes(ingredient_id),
  spec_tier           TEXT NOT NULL CHECK (spec_tier IN ('TIER_1_STRICT_COMMODITY','TIER_2_FUNCTIONAL_EQUIVALENCE')),
  pedigree_basis      canonical_core.pedigree_basis_enum NOT NULL DEFAULT 'KF-S',
  allergen_class      SMALLINT NOT NULL CHECK (allergen_class BETWEEN 0 AND 3),
  allowables_jsonb    JSONB NOT NULL,              -- rheology, drained wt, retained water, micro ceilings
  packaging_jsonb     JSONB NOT NULL,              -- case->inner->unit->serving + is_catch_weight
  storage_jsonb       JSONB NOT NULL,              -- zone, temp_min/max_f, handling_flags
  license_tier        canonical_core.license_tier_enum NOT NULL
                      CHECK (license_tier <> 'ODBL_SHARE_ALIKE_ISOLATED'),
  evidence_id         UUID NOT NULL REFERENCES canonical_core.evidence_artifacts(evidence_id),
  created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (kfs_item_id, revision)
);

-- 2. Process Specifications (KPS-XXX) & Paired Qualifications (KKQ-XXX)
CREATE TABLE canonical_core.process_specifications (
  process_uuid        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  kps_id              TEXT NOT NULL,               -- e.g. 'KPS-501', 'KPS-620'
  revision            TEXT NOT NULL,
  paired_kkq_id       TEXT,                        -- e.g. 'KKQ-501', 'KKQ-620'
  is_special_process  BOOLEAN NOT NULL DEFAULT FALSE,
  kitchen_modes       TEXT[] NOT NULL,             -- '{home,commercial}'
  control_blocks_jsonb JSONB NOT NULL,             -- 6-block engineering contract + epitope_altered flag
  license_tier        canonical_core.license_tier_enum NOT NULL
                      CHECK (license_tier <> 'ODBL_SHARE_ALIKE_ISOLATED'),
  evidence_id         UUID NOT NULL REFERENCES canonical_core.evidence_artifacts(evidence_id),
  UNIQUE (kps_id, revision)
);

-- 3. Qualified Manufacturers List (KQM) & Active KKQ Scopes
CREATE TABLE canonical_core.qualified_manufacturers (
  kqm_id              TEXT PRIMARY KEY,            -- e.g. 'KQM-00187'
  gln                 TEXT UNIQUE,
  facility_name       TEXT NOT NULL,
  facility_mode       TEXT NOT NULL CHECK (facility_mode IN ('MANUFACTURING_PLANT','CO_PACKER','COMMERCIAL_KITCHEN','CLINICAL_KITCHEN')),
  active_kkq_scopes   TEXT[] NOT NULL DEFAULT '{}',
  status              TEXT NOT NULL CHECK (status IN ('CANDIDATE','ACCREDITED','PROBATION_SUSPENDED','REVOKED')),
  accreditation_expiry TIMESTAMPTZ,
  evidence_id         UUID NOT NULL REFERENCES canonical_core.evidence_artifacts(evidence_id)
);

-- 4. Shared Qualification Datasets (KQD)
CREATE TABLE canonical_core.qualification_datasets (
  kqd_id              TEXT PRIMARY KEY,            -- e.g. 'KQD-3100-0004-2026'
  spec_uuid           UUID NOT NULL REFERENCES canonical_core.food_specifications(spec_uuid),
  pedigree_basis      canonical_core.pedigree_basis_enum NOT NULL,
  sample_count_n      INTEGER NOT NULL CHECK (sample_count_n >= 1),
  lot_count           INTEGER NOT NULL CHECK (lot_count >= 1),
  harvest_season_count INTEGER NOT NULL DEFAULT 1,
  statistical_summary_jsonb JSONB NOT NULL,        -- distribution, censoring %, U_99_95 / U_90_95 bounds
  status              TEXT NOT NULL CHECK (status IN ('ACTIVE','DOWNGRADED','SUSPENDED')),
  license_tier        canonical_core.license_tier_enum NOT NULL
                      CHECK (license_tier <> 'ODBL_SHARE_ALIKE_ISOLATED'),
  evidence_id         UUID NOT NULL REFERENCES canonical_core.evidence_artifacts(evidence_id)
);

-- 5. Qualified Products List (KQP) & SKU-to-Spec Mappings
CREATE TABLE canonical_core.product_spec_mappings (
  kqp_id              TEXT PRIMARY KEY,
  canonical_product_id UUID NOT NULL REFERENCES canonical_core.canonical_products(product_id),
  spec_uuid           UUID NOT NULL REFERENCES canonical_core.food_specifications(spec_uuid),
  conformance_type    canonical_core.spec_conformance_enum NOT NULL,
  variance_notes      TEXT,
  kqm_id              TEXT REFERENCES canonical_core.qualified_manufacturers(kqm_id),
  kqd_id              TEXT REFERENCES canonical_core.qualification_datasets(kqd_id),
  kfa_id              TEXT,                        -- FK populated once KFA approved
  kqp_status          TEXT NOT NULL CHECK (kqp_status IN ('APPLICANT','ACTIVE_QUALIFIED','SUSPENDED_HOLD','REVOKED_OBSOLETE')),
  verified_by_role    TEXT NOT NULL CHECK (verified_by_role IN ('RD_OR_CHEF_VERIFIED','ISO17025_LAB','CO_PACKER_ATTESTED','LABEL_PHOTO_EXTRACTED','INFERRED_CANDIDATE')),
  evidence_id         UUID NOT NULL REFERENCES canonical_core.evidence_artifacts(evidence_id),
  updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 6. First Article Reports (KFA), Certificates of Conformance (KCC) & Nonconformance Reports (KNC)
CREATE TABLE canonical_core.first_article_reports (
  kfa_id              TEXT PRIMARY KEY,
  spec_uuid           UUID NOT NULL REFERENCES canonical_core.food_specifications(spec_uuid),
  kqm_id              TEXT NOT NULL REFERENCES canonical_core.qualified_manufacturers(kqm_id),
  form1_part_jsonb    JSONB NOT NULL,
  form2_bom_proc_jsonb JSONB NOT NULL,
  form3_char_jsonb    JSONB NOT NULL,
  status              TEXT NOT NULL CHECK (status IN ('SUBMITTED','APPROVED','REJECTED')),
  evidence_id         UUID NOT NULL REFERENCES canonical_core.evidence_artifacts(evidence_id),
  created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE canonical_core.certificates_of_conformance (
  kcc_id              TEXT PRIMARY KEY,
  kcc_type            TEXT NOT NULL CHECK (kcc_type IN ('LOT_MATERIAL_RELEASE','KPS_CHANGEOVER_CLEARANCE')),
  gs1_digital_link_uri TEXT,
  spec_uuid           UUID REFERENCES canonical_core.food_specifications(spec_uuid),
  process_uuid        UUID REFERENCES canonical_core.process_specifications(process_uuid),
  kqm_id              TEXT NOT NULL REFERENCES canonical_core.qualified_manufacturers(kqm_id),
  lot_code            TEXT,
  pedigree_basis      canonical_core.pedigree_basis_enum NOT NULL,
  allergen_payload_jsonb JSONB NOT NULL,           -- validated against allergen_state_enum
  analytical_jsonb    JSONB NOT NULL,
  signatures_jsonb    JSONB NOT NULL,              -- dual-signature enforcement
  expires_at          TIMESTAMPTZ,
  license_tier        canonical_core.license_tier_enum NOT NULL
                      CHECK (license_tier <> 'ODBL_SHARE_ALIKE_ISOLATED'),
  evidence_id         UUID NOT NULL REFERENCES canonical_core.evidence_artifacts(evidence_id),
  created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE canonical_core.nonconformance_reports (
  knc_id              TEXT PRIMARY KEY,
  severity            TEXT NOT NULL CHECK (severity IN ('CRITICAL_SAFETY_ALLERGEN','MAJOR_FUNCTIONAL','MINOR_COSMETIC')),
  affected_kqp_id     TEXT REFERENCES canonical_core.product_spec_mappings(kqp_id),
  affected_kcc_id     TEXT REFERENCES canonical_core.certificates_of_conformance(kcc_id),
  affected_kqm_id     TEXT REFERENCES canonical_core.qualified_manufacturers(kqm_id),
  disposition         TEXT CHECK (disposition IN ('SCRAP','REWORK_RETEST','DOWNGRADE_CLASS','USE_AS_IS')),
  status              TEXT NOT NULL CHECK (status IN ('OPEN_QUARANTINE','ROOT_CAUSE_INVESTIGATION','MRB_DISPOSITION','CAPA_VERIFIED','CLOSED_ARCHIVED')),
  root_cause_capa_jsonb JSONB NOT NULL DEFAULT '{}'::jsonb,
  evidence_id         UUID NOT NULL REFERENCES canonical_core.evidence_artifacts(evidence_id),
  created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
  -- HARD SAFETY INVARIANT: Prohibit "Use-As-Is" on any Critical Safety/Allergen breach
  CONSTRAINT chk_no_use_as_is_critical CHECK (
    NOT (severity = 'CRITICAL_SAFETY_ALLERGEN' AND disposition = 'USE_AS_IS')
  )
);

-- Non-delete audit discipline: REVOKE DELETE on all conformity tables for knownfood_api & knownfood_ingest
```

# WP-8 · Governance and the proposed rollout

Governance structures, legal interpretations, regulatory recognition and pilot outcomes are proposals. Their adoption and legal status are unverified.

## 8.1 Dual-Arm Institutional Governance (SAE + PRI / MMPDS Model)

The compendium proposes two arms for standards development and conformity assessment. Tax status, independence, recognition and legal implications require review.

1. **Proposed Foundation standards secretariat:**
   - *Mandate:* Owns and publishes open-access specifications (`KFS`, `KPS`, `KTM`, `KAS`, `KHB`, `KRS`), stewards the `KQD` statistical repository, administers the General Coordination Committee (GCC), and maintains the public transparency web portal and free/mission-grant API tiers.
   - *Funding:* Philanthropic grants (food-allergy foundations, pediatric health trusts, USDA AMS regional food system grants), institutional sponsorships (non-voting), and program-related API fees reinvested 100% into open food verification.
2. **Knowing Food Conformity Institute (Independent 501(c)(6) or Accredited Subsidiary Audit & Registry Arm):**
   - *Mandate:* Administers on-site `KKQ` facility/kitchen audits, ISO/IEC 17025 lab proficiency ring trials (`KTM-730`), `KFA` technical reviews, and live `KQP`/`KQM` registries.
   - *Funding:* Self-sustaining fee-for-service audit fees, annual `KQP`/`KQM` listing fees, certification mark licensing, and high-volume enterprise `KCC`/QPL webhook feeds—cleanly isolating commercial conformity operations from 501(c)(3) Unrelated Business Income Tax (UBIT) risk.
3. **General Coordination Committee (GCC) Charter & Clinical Veto:**
   - Four balanced Steering Groups: (1) **Clinical & Patient Safety** (board-certified allergists, clinical toxicologists, RDs, patient advocacy), (2) **Regulatory Liaison** (FDA, USDA AMS/FSIS, Codex observers — non-voting/advisory), (3) **Industry, Supply Chain & Foodservice** (mills, co-packers, hospital/senior-living foodservice directors), and (4) **Analytical & Food Science Academia** (ISO 17025 lab directors, AOAC/AACCI methodologists).
   - *Voting Rule:* Technical Committees draft standards; GCC approves via consensus or $\ge 2/3$ supermajority with strict financial Conflict-of-Interest recusal.
   - *Clinical Absolute Veto:* The **Clinical & Patient Safety Steering Group** holds an absolute veto over any proposed relaxation of `KAS` Reference Doses, `KQD` sample-size bounds, `AllergenState` fail-closed rules, or `KTM` analytical rigor.
4. **Arm's-Length Ecosystem Separation (IRS Private-Benefit Guardrail):**
   - Commercial SaaS platforms (including **MagicMenu**) and foodservice operators consume `KnownFood.org` specifications, `KQP`/`KQM` registries, and metered APIs strictly under published, non-exclusive, arm's-length Enterprise API terms identical to any third-party licensee.
   - Zero exclusive data access, zero preferential API pricing, independent AWS account/VPC/billing isolation, and zero board control by any single commercial licensee.

## 8.2 Regulatory Recognition Strategy (OMB Circular A-119 / FAA-SAE Analog)

Under the **National Technology Transfer and Advancement Act (NTTAA, P.L. 104-113)** and **OMB Circular A-119**, federal agencies are directed to adopt voluntary consensus standards developed by open, balanced, due-process SDOs rather than inventing redundant government-unique rules.

1. **ANSI Accreditation Readiness (Months 12–24):** Align GCC Bylaws, public-comment periods (45-day open review), appeals mechanisms, and balanced Steering Group representation with **ANSI Essential Requirements** so `KAS`, `KTM`, and `KPS` standards qualify legally as Voluntary Consensus Standards (VCS).
2. **FDA Recognition Path (FAA Advisory Circular Analog):**
   - Submit `KAS-000`/`KAS-001`–`009`, `KTM-700`–`730`, and `KPS-501` as voluntary consensus packages to FDA Human Foods Program (HFP) for formal recognition under FSMA Preventive Controls (21 CFR Part 117) allergen control guidance and FDA's two-method ELISA confirmation framework—mirroring how FAA Advisory Circulars recognize SAE AMS/ARP standards as acceptable means of compliance.
3. **USDA AMS & FSIS Alignment:**
   - Co-publish clean crosswalks linking `KFS-XXXX-YYYY` configurations directly to USDA AMS CIDs and USDA Food Buying Guide crediting so K-12 school districts, VA hospitals, and senior-living operators can legally cite `KFS` IDs in public competitive RFPs.
4. **Codex Alimentarius Observer Track (Months 24–36):**
   - Apply for international NGO observer status with the Codex Committee on Food Labelling (CCFL) and Codex Committee on Food Hygiene (CCFH), contributing pooled `KQD` statistical evidence to strengthen Codex CXS 1-1985 toward symmetric PAL enforcement.

## 8.3 Detailed 36-Month Phased Execution Plan (Phases 0–3)

### Quarter-by-Quarter Execution Roadmap

| Phase | Quarter | Core Technical & Standards Deliverables | Exit Criteria / Gate |
| :--- | :--- | :--- | :--- |
| **Phase 0: Charter & Public Baseline** | **Q1** (M1–M3) | Incorporate 501(c)(3) Foundation; publish GCC Bylaws & Clinical Veto Charter; seat 4 Steering Groups; deploy `canonical_core` PostgreSQL DDL (`food_specifications`, `process_specifications`, `KQP`/`KQM`/`KQD`/`KCC`/`KFA`/`KNC`). | Bylaws ratified; 4 Steering Groups seated; Alembic migrations passing; clean-room firewall CI tests green. |
| | **Q2** (M4–M6) | Ingest federal public-domain baselines (USDA AMS CIDs, IMPS, FDC, FBG, Retention R6, Yields R2, FoodKeeper, FDA 21 CFR & Food Code 2026); publish first **100 Pareto `KFS` specs at `KF-S` basis** + draft `KHB` statistical chapter + `KAS-000`–`015` for public comment. | 100 `KFS` specs live at `knownfood.org/spec/*`; `KAS-000`/`001` & `KTM-700`–`730` published for 45-day public comment. |
| **Phase 1: "Fastener Moment" Pilot** | **Q3** (M7–M9) | Ratify `KAS-000`, `KAS-001`–`005`, `KAS-010`, `KTM-700`–`730`, `KPS-410`/`KKQ-410`, `KPS-501`/`KKQ-501`, `KPS-620`/`KKQ-620`; launch **5-Lab ISO 17025 Inter-Lab Ring Trial (`KTM-730`)** on Peanut, Milk, Sesame, Tree Nuts & Gluten across pilot matrices. | GCC $\ge 2/3$ approval (zero Clinical veto); ring-trial sample panel distributed to 5 ISO 17025 labs. |
| | **Q4** (M10–M12) | Complete ring trial ($\text{RSD}_R \le 25\%$, $|z_i| \le 2.0$); publish first **25 `KF-A`/`KF-B` `KQD` datasets**; complete initial `KFA` packages with 3 pilot suppliers/mills (`KFS-1100`, `KFS-2100`, `KFS-3100`) and 2 clinical/senior-living kitchens (`KKQ-501`, `KKQ-620`). | First certified `KF-A` `KQD` published; first 5 `KQM` sites & 25 `KQP` SKUs live with JSON-LD `KCC` eCoAs. |
| **Phase 2: Recipe Graph & Conformity Scale** | **Q5–Q6** (M13–M18) | Launch Knowing Food Conformity Institute; release open-source **`KRS` Recipe Graph Compiler** (weakest-link pedigree, moisture concentration, `KPS-501` token check, USDA True Retention, Atwater gate); launch Co-Packer `/brands` spec-mapping on-ramp & Open Bid-Sheet Export. | 20+ qualified processors/kitchens on `KQM`; 250+ SKUs on `KQP`; MagicMenu & $\ge 2$ external platforms consuming arm's-length API. |
| | **Q7–Q8** (M19–M24) | Expand catalog to **400 `KFS` specs** and **40 `KPS`/`KKQ` pairs**; launch automated `KNC` recall/drift webhook cascade (openFDA + USDA FSIS + receiving-dock label photos); complete ANSI SDO procedural audit. | 100+ `KQM` sites; 1,000+ `KQP` SKUs; ANSI accreditation application filed; first annual `KQD` CUSUM surveillance completed. |
| **Phase 3: Ecosystem Scale & Regulatory Recognition** | **Q9–Q10** (M25–M30) | Expand to full Codex/EU 14+ allergens (`KAS-011`–`015`) & 100+ `KPS` industrial/clinical unit operations; launch Conformity Institute Certification Mark; submit `KAS`/`KTM`/`KPS-501` consensus package to FDA HFP & USDA AMS. | FDA/USDA formal technical review underway; 300+ `KQM` sites; regional Fair Price Index live across top 100 `KFS` specs. |
| | **Q11–Q12** (M31–M36) | Achieve self-sustaining operational break-even via Conformity Institute audit fees, `KQP`/`KQM` listings, and enterprise API tiers; apply for Codex CCFL/CCFH observer status; publish `KHB` Edition 2. | $\ge 500$ `KQM` facilities/kitchens, $\ge 5,000$ `KQP` SKUs, self-funded Secretariat + Conformity Institute. |

### Phase 1 "Fastener Moment" Pilot Blueprint (Months 7–12)
- **Target Vertical:** **Pediatric & Senior-Living Clinical Allergen-Safe Staples & Dysphagia Nutrition** (highest clinical consequence, clear institutional buyers, acute dissatisfaction with defensive PAL and shrinkflated broadline SKUs).
- **Target Analyte & Spec Scope:** 5 core analytes (`KAS-001` Peanut, `KAS-002` Milk, `KAS-004` Speciated Tree Nuts [Cashew/Walnut/Hazelnut], `KAS-005` Sesame, `KAS-010` Celiac Gluten) across 5 anchor materials (`KFS-1100` Flour, `KFS-1200` GF Oats, `KFS-2100` Diced Tomatoes, `KFS-3100` Chicken Breast, `KFS-5100` Frying Oil) and 3 special processes (`KPS-410`, `KPS-501`, `KPS-620`).
- **ISO/IEC 17025 Multi-Lab Ring Trial Design (`KTM-730`):**
  - **Labs:** 5 independent ISO/IEC 17025 accredited laboratories (3 commercial North American food-allergen labs + 2 university food-allergy research labs).
  - **Matrix Panel (4 matrices):** Raw dry grain (`KFS-1100`/`1200`), acidic canned vegetable (`KFS-2100`), cooked protein purée (`KRS-001`/`KPS-620`), and high-lipid fried matrix (`KPS-410`/`KFS-5100`).
  - **Sample Count:** 4 matrices $\times$ 3 incurred concentration levels ($0$ blank, $1\times\text{Tier 1 Action Level}$, $1\times\text{Tier 2 Action Level}$) $\times$ 3 replicates $\times$ 5 labs $\times$ 2 orthogonal methods (ELISA `KTM-700`/`702`/`705`/`715` + LC-MS/MS `KTM-701`) $= \mathbf{360\text{ blind analytical determinations}}$ per analyte ($1,800$ total determinations across the 5-analyte pilot).
The proposed pilot would require standards editors, analytical laboratories, clinical reviewers and software engineers. Internal staffing and budget figures are omitted.

# MATRIX · Cross-document dependency matrix

The matrix records the author’s proposed dependencies. Each link still needs independent review.

## matrix Cross-document dependency matrix

Every specification, test method, qualification, and conformity artifact referenced across Work Packages 1–8 resolves cleanly below:

| Document ID | Class | Defined In | Upstream Dependencies | Downstream Consumers | Resolution Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`KAS-000`** | Allergen Framework | WP 3.1 | `KHB`, `KQD`, `KNC` | All `KAS-001`–`016`, `KFS`, `KPS`, `KRS`, `KCC`, `KQP` | Proposed link |
| **`KAS-001`** | Peanut Spec | WP 3.2 | `KAS-000`, `KTM-700`, `KTM-701`, `KTM-710`, `KTM-720` | `KFS-1100`, `KFS-2100`, `KFS-3100`, `KPS-410`, `KPS-501`, `KRS-001` | Proposed link |
| **`KAS-002`–`016`** | Analyte Series & Watchlist | WP 3.3 | `KAS-000`, `KTM-701`–`709`, `KTM-714`–`725` | All `KFS`, `KPS-410`, `KPS-501`, `KRS-001` | Proposed link |
| **`KHB`** | Statistical Handbook | WP 2.1–2.4 | `KTM-810`, `KTM-820`, USDA/FDA public baselines | `KQD`, `KAS-000`, `KFS`, `KRS` Compiler | Proposed link |
| **`KQD`** | Qualification Dataset | WP 2.3, 7.2 | `KHB`, `KTM-720`, `KTM-730`, `KTM-810`, `KTM-820` | `KQP`, `KCC`, `KAS-000`, `KFS-1100`/`2100`/`3100` | Proposed link |
| **`KTM-110`–`430`** | Phys/Comp/Micro/Chem Methods | WP 4.1 | AOAC, AACCI, FDA BAM, USDA, IDDSI | `KFS-1100`, `KFS-2100`, `KFS-3100`, `KPS-410`, `KPS-620`, `KFA` | Proposed link |
| **`KTM-700`** | Peanut ELISA | WP 4.2 (M1) | `KTM-720`, `KTM-730`, AOAC App. M | `KAS-001`, `KFS-1100`, `KPS-410`, `KPS-501`, `KCC` | Proposed link |
| **`KTM-701`** | Multi-Allergen LC-MS/MS | WP 4.2 (M2) | `KTM-720`, ISO 17025 | `KAS-001`–`014`, `KTM-700`, `KNC` Arbitration | Proposed link |
| **`KTM-702`–`725`** | Sibling Allergen Methods | WP 4.1 | `KTM-720`, `KTM-730` | `KAS-002`–`016`, `KPS-410`, `KCC` | Proposed link |
| **`KTM-710`** | Surface Swab & CIP Rinse | WP 4.2 (M3) | `KAS-000` | `KPS-410`, `KPS-501`, `KKQ-501`, `KPS-620`, `KRS-001` | Proposed link |
| **`KTM-720`** | Particulate Composite Sampling | WP 4.2 (M4) | `KHB` (Poisson/ISM) | `KTM-700`, `KTM-701`, `KQD`, `KFS-1100`, `KAS-001`/`004`/`005` | Proposed link |
| **`KTM-730`** | Kit Bridging & Ring Trial | WP 4.2 (M5) | ISO 17025, ISO 13528 | `KQD`, `KTM-700`, Phase 1 Pilot | Proposed link |
| **`KTM-810`–`820`** | Statistical Methods | WP 2.1, 4.1 | MMPDS Ch. 9 | `KHB`, `KQD`, `KQP` Surveillance | Proposed link |
| **`KFS-1100`** (`-0001`–`-0005`) | HRW Bread Flour | WP 5.2 | `KAS-000`/`001`/`006`/`010`, `KTM-120`/`210`/`310`/`320`/`410`/`700`/`720`, `KKQ-110`/`420`/`501` | `KQP`, `KFA`, `KCC`, Bakery `KRS` | Proposed link |
| **`KFS-2100`** (`-0001`–`-0004`) | Canned Diced Tomatoes | WP 5.3 | `KAS-000`, `KTM-110`/`150`/`230`/`330`/`410`/`430`, `KKQ-501`/`510` | `KQP`, `KFA`, `KCC`, `KRS-001` | Proposed link |
| **`KFS-3100`** (`-0001`–`-0004`) | Chicken Breast B/S | WP 5.4 | `KAS-000`, `KTM-130`/`210`/`220`/`230`/`310`, `KKQ-501`/`510` | `KQP`, `KFA`, `KCC`, `KPS-410`, `KPS-620`, `KRS-001` | Proposed link |
| **`KFS-5100` / `7100` / `9300`** | Oil / Stock / Xanthan (Seed Set) | WP 5.1 | `KAS-000`, `KTM-140`/`420` | `KPS-410`, `KPS-620`, `KRS-001` | Proposed link |
| **`KPS-410` ↔ `KKQ-410`** | Deep-Fry, Dedicated Oil | WP 6.2 | `KFS-5100`, `KAS-000`/`001`/`010`, `KTM-140`/`420`/`700`/`710`/`715` | `KQM`, `KFA`, `KCC`, Fried `KRS` | Proposed link |
| **`KPS-501` ↔ `KKQ-501`** | Allergen Changeover | WP 6.3 | `KAS-000`, `KTM-700`/`701`/`710`/`720` | `KQM`, `KFA`, `KCC`, `KFS-1100`/`2100`/`3100`, `KPS-410`, `KPS-620`, `KRS-001` | Proposed link |
| **`KPS-620` ↔ `KKQ-620`** | Purée to IDDSI Level 4 | WP 6.4 | `KFS-3100`/`2100`/`7100`/`9300`, `KPS-501`, `KPS-630`, `KTM-160`/`710` | `KQM`, `KFA`, `KCC`, `KRS-001` | Proposed link |
| **`KPS-110` / `120` / `420` / `510` / `630`** | Paired Supporting Processes | WP 1.2, 6.1 | FDA Food Code 2026, `KKQ-110`/`420`/`510`/`630` | `KFS-1100`/`2100`/`3100`, `KPS-620`, `KRS-001` | Proposed link |
| **`KRS-001`** | Worked Computable Recipe DAG | WP 7.2(C) | `KFS-3100-0004`, `KFS-2100-0003`, `KFS-5100-0001`, `KPS-110`/`120`/`501`/`620`, `KKQ-620`, `KCC` | Clinical Menu Compiler & `canonical_core` API | Proposed link |
| **`KQP`, `KQM`, `KFA`, `KCC`, `KNC`** | Conformity & Audit Artifact Chain | WP 7.1, 7.2(D) | All `KFS`, `KPS`, `KKQ`, `KTM`, `KAS`, `KQD`, `evidence_artifacts` | Live Registries, Automated Recall/Drift Cascades & Arm's-Length Enterprise APIs | Proposed link |
