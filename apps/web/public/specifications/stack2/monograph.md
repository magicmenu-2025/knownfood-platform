# The Culinary Physics, Flavor Engineering & Computable DAG Specification Monograph

Cooking is applied transport phenomena, macromolecular chemistry, and multisensory neurobiology operating within tight thermodynamic boundaries. This technical monograph establishes the invariant physical, chemical, and sensory laws required to model any culinary preparation as a computable Directed Acyclic Graph (DAG) of state transformations for culinary intelligence platforms such as MagicMenu and Knowing.Food, while serving as the canonical scientific textbook—indexed by Unit Operation IDs (`UO-01` through `UO-30`), Visual Diagrams (`DIAG-4.1` through `DIAG-4.5`), Quantitative Threshold Tables (`TAB-4.1` through `TAB-4.5`), and Master Reference IDs (`REF-01` through `REF-46`). Across heat transfer, mass transfer, macromolecular kinetics, and human chemosensation, repeatable culinary excellence reduces to managing energy flux, surface water activity ($a_w$), pH, ionic strength, mechanical shear, and molecular solvent partitioning across sequential and parallel state gates.

Three foundational engineering constraints govern both human kitchen execution and automated recipe validation. First, thermal energy delivery is bounded by the 212°F (100°C) liquid-to-vapor phase-change wall at sea level—which drops to 202.4°F (94.7°C) at 5,280 ft (1,609 m) elevation—where water's latent heat of vaporization (2,257 kJ/kg) is 6.74 times greater than the sensible heat required to raise it from 68°F (20°C) to boiling. Under standard physical material properties, evaporating just 24.0 g (1.6 tbsp) of room-temperature surface moisture completely exhausts the 62.1 kJ browning reserve of a 1.5 kg cast-iron skillet base preheated to 446°F (230°C). Second, biological state changes—including myofibrillar protein coagulation, collagen-to-gelatin hydrolysis, pectin solubilization, starch gelatinization, and *Salmonella* pasteurization—obey continuous Arrhenius time-temperature kinetics rather than binary temperature switches. Third, human flavor perception is a brain-level integration of gustatory ion channels and G-protein-coupled receptors, retronasal volatile partitioning across polar and apolar solvents, trigeminal chemesthesis, and thermally gated signaling pathways such as TRPM5.

Operationalizing these physical laws as a deterministic validation layer over open-source culinary datasets also demands rigorous legal and evidentiary discipline. While public-domain and open-attribution resources such as USDA FoodData Central (CC0 1.0), FoodOn (CC BY 4.0), and Open Food Facts (ODbL, subject to share-alike rules) are cleared for commercial product integration, the largest academic recipe and flavor-compound repositories—including Recipe1M+, RecipeNLG, FlavorDB2, and FooDB—carry non-commercial or unverified scraping restrictions and must be isolated to non-commercial research unless separately licensed. Equally important, empirical food-science measurements overturn persistent culinary folklore regarding searing moisture seals, resting juice reabsorption, cooking oil smoke points, and deep marinade penetration.

---

## PART I: The Physics & Chemistry of Food Transformation (The Invariant Laws)

Every culinary procedure modifies the enthalpy, phase state, chemical potential, or microstructural architecture of biological tissue. Deconstructing kitchen craft from first principles exposes three coupled physical domains: heat transport, moisture and mass transport, and macromolecular kinetics.

### 1.1 Thermodynamics & Heat Transfer in Kitchens

Thermal cooking is the deliberate creation of spatial and temporal temperature fields inside a food matrix. Five physical mechanisms transport thermal energy from kitchen appliances into food, spanning four orders of magnitude in surface heat-transfer efficiency.

#### The Five Kitchen Heat-Transfer Modes

**Conduction** moves thermal energy via direct molecular collision and free-electron drift across solid interfaces, governed by Fourier's Law:

$$q = -k A \frac{dT}{dx}$$

where $q$ is heat flow rate (W), $k$ is thermal conductivity in W/(m·K), $A$ is contact surface area (m²), and $dT/dx$ is the spatial temperature gradient. Inside solid foods, conduction is strictly the rate-limiting bottleneck. Because raw foods are 70%–95% water embedded in organic polymer networks, their thermal conductivity is low (0.40–0.55 W/(m·K)) and their thermal diffusivity ($\alpha = k / (\rho c_p)$) sits near 0.12–0.14 mm²/s. Consequently, conductive heating time to the thermal center scales with the square of food thickness ($t \propto L^2 / \alpha$): doubling the thickness of a steak, fillet, or roast quadruples the time required to heat its core.

**Natural versus Forced Convection** transfers heat between a moving fluid (air, oil, water, or steam) and a food surface according to Newton's Law of Cooling:

$$q = h_c A (T_{\text{fluid}} - T_{\text{surface}})$$

where $h_c$ is the convective heat-transfer coefficient in W/(m²·K). In a static conventional oven relying on **natural (free) convection** in dry air, buoyancy drives sluggish airflow yielding an extremely low $h_c$ of 5–37 W/(m²·K) (typically near 5–15 W/(m²·K) around a cool roast), leaving an insulating stagnant boundary layer of cool humid air hugging the food. Engaging **forced convection** (convection ovens and air fryers) mechanically strips away that boundary layer, raising $h_c$ into the 10–200 W/(m²·K) range as air velocity increases, approximated empirically by $h_c = 1.16(10.45 - v + 10\sqrt{v})$ for relative air speeds $v$ between 2 and 20 m/s. Faster airflow accelerates both sensible heating and evaporative drying, which is why precision roasting protocols drop convection oven setpoints by roughly 25°F (15°C) relative to static ovens (e.g., 250°F / 120°C convection versus 275°F / 135°C non-convection). **Liquid immersion** escalates heat transfer markedly: free convection in cooking oil achieves 50–350 W/(m²·K) (rising sharply during turbulent surface boiling in deep frying), circulated sous-vide water baths operate around 95–100 W/(m²·K), general water convection spans 50–3,000 W/(m²·K) (up to 10,000 W/(m²·K) under forced flow), and vigorously boiling water reaches 3,000–100,000 W/(m²·K). At the upper extreme, **condensing saturated steam** (steamers and combi-ovens) releases water's full latent heat of vaporization (~2,257 kJ/kg) directly upon contact with any surface below 212°F (100°C), generating massive heat-transfer coefficients of 5,000–100,000 W/(m²·K). Combi-ovens exploit humidity control to tune the food's actual surface temperature continuously between the evaporative wet-bulb temperature and the dry-bulb air temperature.

**Thermal Radiation** transmits infrared electromagnetic energy across empty space without needing a fluid medium, scaling steeply with the fourth power of absolute temperature ($T^4$) and surface emissivity ($\varepsilon$). Broilers, salamanders, glowing charcoal embers, and dark oven cavities deliver substantial radiative flux. Because radiant intensity falls off rapidly with distance and depends on optical absorption, dark matte baking sheets and loaf tins absorb far more infrared energy—producing deeper bottom crusts at identical air temperatures—than shiny reflective aluminum trays.

**Electromagnetic Induction** bypasses burner-to-pan contact resistance by generating heat directly within the cookware base. A flat copper coil beneath an electrically non-conductive glass-ceramic cooktop carries high-frequency alternating current (20–100 kHz), projecting an oscillating magnetic field into ferromagnetic cookware (cast iron, carbon steel, or ferritic 430 stainless-steel clad bases). Per Faraday's law, the changing field induces circulating **eddy currents** concentrated near the base surface via the skin effect, producing resistive Joule heating ($I^2R$). Simultaneously, rapidly flipping magnetic domains inside ferromagnetic alloys dissipates additional energy through **magnetic hysteresis**. Together, eddy currents and hysteresis deliver roughly 90% energy transfer efficiency—substantially higher than open gas flames—with near-instantaneous thermal throttling.

**Dielectric Heating (Microwave Ovens)** operates via a magnetron radiating non-ionizing electromagnetic waves at 2.45 GHz (wavelength ~12 cm) inside a reflective metal cavity. Contrary to widespread myth, 2.45 GHz is *not* water's resonant frequency; it sits well below water's maximum absorption region within the unlicensed ISM radio band specifically so waves penetrate several millimeters to centimeters rather than dumping all energy into the outermost skin. Volumetric heating ($Q = 2\pi f \varepsilon_0 \varepsilon'' |E|^2$) occurs as polar water molecules twist to track the oscillating electric field and dissolved salt ions oscillate frictionally. Crucially, microwaves do *not* heat from the inside out: wave power decays exponentially inward, dropping to $1/e$ (~37%) at a **penetration depth** of roughly 1.4 cm in pure water at 77°F (25°C) and narrowing from 9 mm at 68°F (20°C) to 5.6 mm at 176°F (80°C) in salted mashed potatoes. Cores deeper than this shell warm strictly via ordinary thermal conduction from heated outer layers. Because water molecules immobilized in crystalline ice cannot rotate freely, frozen tissue has a very low dielectric loss factor compared to liquid meltwater—causing early thawed pockets to absorb energy preferentially and create scalding edges around frozen centers unless power is pulsed and rested.

#### Cookware Materials and Food Matrices: Thermal Engineering Properties

Evaluating cookware rigorously requires separating four distinct physical properties routinely conflated in kitchen marketing: **thermal conductivity** ($k$, governing lateral heat spreading and elimination of hot spots), **specific heat capacity** ($c_p$, thermal energy stored per kilogram per Kelvin), **areal thermal mass** ($C_{\text{areal}} = L \rho c_p$, controlling resistance to surface temperature collapse when cold food loads the pan), and **thermal diffusivity** ($\alpha = k / (\rho c_p)$, determining how fast temperature changes propagate through the pan when burner power adjusts).

| Material / Matrix | Thermal Conductivity k (W/m·K) | Density ρ (kg/m³) | Specific Heat c_p (J/kg·K) | Thermal Diffusivity α (mm²/s) | Typical Gauge (mm) | Areal Thermal Mass (kJ/m²·K) | Primary Culinary Role & Trade-Off |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Copper (C11000, lined)** | 398–400 | 8,960 | 385 | 115.4 | 2.5 | 8.62 | Fastest thermal response and lateral evenness; premier for sugar work, sauces, and emulsions; reactive unless tin/SS-lined. |
| **Aluminum (Pure 1100)** | 222–235 | 2,710 | 904 | 90.6 | 3.0 | 7.35 | Highest heat capacity per unit mass; lightweight and affordable; soft and acid-reactive unless anodized or clad. |
| **Aluminum (3003/3004 cookware alloy)** | 162 | 2,730 | 893 | 66.5 | 3.0 | 7.31 | ~42% of copper's k at 440°F, yet ~1.65× copper's diffusivity per pound; core engine of clad pans and sheet trays. |
| **3-Ply Clad Stainless (0.4 SS / 1.7 Al / 0.5 430 SS)** | 113.4 (lat) / 47.8 (norm) | 4,497 (eff.) | 643 (eff.) | 39.2 (lat) | 2.6 | 7.52 | Optimal all-around compromise: inert 18/10 surface, induction-ready 430 base, rapid lateral spreading via thick Al core. |
| **Carbon Steel (1018/1020)** | 46–54 (51) | 7,870 | 486 | 13.3 | 2.5 | 9.56 | Same conductivity as cast iron at thinner gauge; responsive and tossable for woks and sauté pans; requires seasoning. |
| **Gray Cast Iron (Class 30)** | 50 | 7,200 | 460 | 15.1 | 4.5 | 14.90 | Massive areal thermal mass for searing and frying, but low k creates severe burner hot spots without slow preheating. |
| **Enameled Cast Iron (4.5 CI + 2×0.4 Enamel)** | 42.6 (lat) / 6.5 (norm) | 6,491 (eff.) | 480 (eff.) | 13.7 (lat) | 5.3 | 16.50 | Non-reactive Dutch ovens for acidic braises and sourdough baking; insulating enamel (k = 1.1) buffers scorch but risks thermal shock. |
| **Unclad Stainless Steel (304 / 18-10)** | 15.9–16.2 | 8,000 | 500 | 4.05 | 2.5 | 10.00 | ~25× worse conductor than copper; severe localized scorching if unclad; unsuitable alone for reductions. |
| **Pyrex Borosilicate Glass** | 1.14 | 2,230 | 750 | 0.68 | 5.0 | 8.36 | Thermal insulator; unsuitable for stovetop conduction, ideal for gentle oven baking where slow edge browning is desired. |
| **Liquid Water (20°C / 100°C)** | 0.598 / 0.679 | 998 / 958 | 4,184 / 4,216 | 0.143 / 0.168 | — | — | High-c_p thermal sink; dominates specific heat and diffusivity of fresh animal and plant tissues. |
| **Lean Beef (75%–79% water)** | 0.48 (⊥) / 0.43 (∥) | 1,070 | 3,520 | 0.127 | — | — | Thermal conductivity varies 15%–30% across vs. along muscle fibers; low α creates steep radial gradients during searing. |
| **Potato (78% water)** | 0.55 | 1,080 | 3,600 | 0.141 | — | — | High water and starch density; uniform isotropic conduction. |
| **Bread Dough (45% water)** | 0.40 | 1,150 | 2,800 | 0.124 | — | — | Low k insulates loaf core during early oven spring, extending yeast CO₂ generation before thermal kill. |
| **Vegetable Oil (20°C / 180°C)** | 0.17 / 0.15 | 920 / 810 | 1,950 / 2,350 | 0.095 / 0.079 | — | — | Roughly half the volumetric heat capacity of water; fills microscopic surface voids between food and pan to displace insulating air. |
| **Dry Oven Air (356°F / 180°C)** | 0.037 | 0.78 | 1,020 | 46.5 | — | — | Extremely low volumetric heat capacity (0.001 MJ/m³·K); ~4,000× less heat stored per volume than water. |

Two counterintuitive cookware rules follow directly from these properties. First, **cast iron does not heat evenly**. Because gray cast iron conducts heat roughly three times worse than cookware-grade aluminum and eight times worse than copper, heat spreads slowly across the skillet floor while radiative loss vents heat from the surface, locking persistent hot spots directly over burner rings. Cast iron's formidable searing power derives entirely from its high areal thermal mass (14.90 kJ/m²·K at 4.5 mm)—and manifests only *after* a slow stovetop or oven preheat equalizes its base temperature. Second, **thin aluminum pans still spike over flames despite high conductivity**, whereas thick-core 3-ply clad stainless steel pairs high lateral spreading (113.4 W/(m·K)) with non-reactive 18/10 surfaces and structural stability.

#### The 212°F (100°C) Phase-Change Wall and Pan Heat-Flux Collapse

The most restrictive thermodynamic barrier in cooking is the boiling point of liquid water: **212°F (100°C)** at sea level (101.3 kPa), falling to **202.4°F (94.7°C)** at 5,280 ft (1,609 m) elevation (83.4 kPa, e.g., Denver, Colorado). Wherever free liquid water coats a food surface, incoming heat is diverted into breaking intermolecular hydrogen bonds to generate steam rather than raising surface temperature.

Heating 1 kg of liquid water from 68°F (20°C) to 212°F (100°C) absorbs **334.7 kJ** of sensible heat, whereas converting that same 1 kg of 212°F water into steam absorbs **2,257 kJ** of latent heat of vaporization—**6.74 times** the sensible heating load. Because rapid Maillard browning requires surface temperatures above **285°F (140°C)**, wet food surfaces are physically pinned at least 73°F (40°C) below the browning regime until moisture clears.

This latent-heat sink quantifies **pan overcrowding and heat-flux collapse** exactly. Consider a 10-inch cast-iron skillet whose 1.5 kg flat cooking base is preheated to 446°F (230°C). Cooling that iron base down to the 284°F (140°C) Maillard floor releases:

$$\Delta Q = m c_p \Delta T = 1.5\text{ kg} \times 0.460\text{ kJ/(kg}\cdot\text{K)} \times 90\text{ K} = 62.1\text{ kJ}$$

Warming 1 g of 68°F (20°C) water to boiling and vaporizing it absorbs $0.335 + 2.257 = 2.592\text{ kJ}$. Therefore, evaporating just **24.0 g (1.6 tbsp)** of surface moisture completely exhausts the Maillard thermal reserve of a 1.5 kg cast-iron base; on a lighter 0.6 kg aluminum skillet base (48.6 kJ reserve), just **18.8 g (1.3 tbsp)** collapses the surface below browning temperature. On a 1,500 W burner model, recovering that 62.1 kJ deficit requires over 40 seconds of full-power heating even at ideal 100% coupling. Loading crowded, damp meat cubes or high-water mushrooms (>90% water) dumps liquid faster than burner flux can vaporize it, crashing the skillet to 212°F (100°C) and silently degrading a sear (`UO-08`) into a gray steaming bath (`UO-15`).

#### Gradient Cooking, Equilibrium Cooking, and Carryover Heuristics

Every thermal unit operation balances between two regimes. **Gradient cooking** (searing, grilling, broiling, high-heat roasting) exposes food to a medium far hotter than its target core (e.g., 400–500°F / 204–260°C for a 130°F / 54.4°C center). High exterior flux drives rapid surface dehydration and deep Maillard crust formation, at the cost of a steep radial temperature gradient—an overcooked gray outer band surrounding a narrower target core and substantial post-removal **carryover cooking**. **Equilibrium cooking** (sous-vide, controlled poaching, low-temperature combi-roasting) holds the cooking medium at or barely above the target core temperature (e.g., 131°F / 55°C water bath). As the interior asymptotically approaches the medium temperature, the radial gradient vanishes, eliminating overcooked margins and collapsing carryover rise to ~0°F (0°C). **Reverse-searing** (`UO-12` followed by `UO-08`) uncouples the two goals: an initial low-gradient roast cooks the interior evenly while drying the outer pellicle, enabling a brief 45–60 second/side high-flux final sear that builds crust before heat can conduct deep enough to widen the gray band.

**Carryover Cooking Mechanics and Empirical Benchmarks:** Driven by the Second Law of Thermodynamics, residual thermal energy stored in a hot exterior crust (often >195°F / 90°C) continues migrating inward toward the cooler core after heat removal, even as the surface cools into ambient air. Five variables govern $\Delta T_{\text{carry}}$: mass and thickness, geometry / surface-area-to-volume ratio (thin steaks and fish fillets rise only 2–5°F / 1–3°C, whereas whole roasts and turkeys climb 10–15°F / 5–8°C, and up to 25°F / 14°C in very large high-temp roasts), ambient temperature differential, water content, and holding enclosure (tight foil traps heat and softens crusts). In controlled ThermoWorks trials, a pork loin roasted at 425°F (218°C) carried over **15.5°F (8.6°C)**—**9°F (5°C) more** than an identical loin roasted at 300°F (149°C)—while 260–286 g beef chunks rose 8.4°F (4.7°C) out of a 300°F oven versus 3.9°F (2.2°C) for pork, and 13.2°F (7.3°C) out of a 425°F oven versus 11.0°F (6.1°C) for pork. Controlled resting experiments (Chris Young / Serious Eats 2025) challenge the folklore that resting "reabsorbs" expelled juices: when matched at identical final slicing temperature, rested and unrested steaks lose virtually identical moisture; resting improves juiciness by letting carryover finish predictably without overshoot and letting internal vapor pressure subside before carving.

---

### 1.2 Water, Moisture & Mass Transfer

Water accounts for 60%–95% of fresh animal and plant foods and mediates microbial survival, enzymatic kinetics, crust crispness, and solute transport.

#### Free Water, Bound Water, Osmosis, Capillary Action, and Water Activity (a_w)

Total moisture percentage cannot predict microbial safety or browning velocity; the governing thermodynamic metric is **water activity ($a_w$)**, defined as $a_w = P / P_0 = \text{ERH}/100$. Water coordinated around ionic salts, sugar hydroxyls, or charged protein groups constitutes **bound water**, whereas **free water** retains bulk vapor pressure. **Osmosis** drives water across semi-permeable membranes toward high-solute surfaces, while **capillary action** draws liquid water or frying oil through microscopic intercellular channels and porous crusts.

| Water Activity (a_w) Band | Representative Culinary Foods | Microbial Growth Boundary | Key Chemical & Enzymatic Kinetics |
| :--- | :--- | :--- | :--- |
| **0.95 – 0.99** | Fresh meats, fish, poultry, raw produce, milk (~0.97), liverwurst (0.96), cheese spread (0.95) | Rapid proliferation of *Salmonella*, *E. coli*, *Listeria*, *Pseudomonas*, and *Clostridium botulinum* | Maillard reaction suppressed by reactant dilution; rapid enzymatic activity |
| **0.91 – 0.94** | Red bean paste (0.93), caviar (0.92), lightly cured meats | Minimum growth floor for *C. botulinum* (~0.93, up to 0.96 by matrix) and most spoilage bacteria (~0.91) | Slowing bacterial spoilage; proteolytic aging proceeds |
| **0.86 – 0.90** | Fermented dry sausages, concentrated syrups | Most yeasts grow ≥0.88; aerobic *Staphylococcus aureus* grows down to 0.86 | Transitional zone approaching bacterial inhibition |
| **0.85 (FDA Cutoff)** | Regulatory boundary for low-acid/acidified shelf-stable foods (21 CFR 113) | **Pathogenic bacteria effectively halted ≤0.85** | Surface crusts crossing downward enter accelerated browning |
| **0.60 – 0.85** | Salami (0.82), soy sauce (0.80), fudge sauce (0.83), jams, dried fruit (0.60–0.75), peanut butter (0.70), dry milk (0.70) | Bacterial growth halted; molds and osmophilic yeasts survive down to ~0.60–0.80 | **Peak Maillard reaction velocity (optimal a_w 0.60–0.80)**; lipid oxidation remains active |
| **< 0.60** | Dried pasta, crackers, spices, granulated sugar, crisp fried crusts (<5% moisture) | **Microbial proliferation physically impossible** | Glassy, crisp brittle fracture mechanics; slow non-enzymatic reactions |

#### Fickian Diffusion: Why Salt Penetrates Meat and Marinades Do Not

Unstirred solute transport through stationary biological tissue follows **Fick's Second Law of Diffusion**:

$$\frac{\partial C}{\partial t} = D_{\text{eff}} \nabla^2 C$$

with characteristic penetration depth $x \approx \sqrt{2 D_{\text{eff}} t}$. ¹H and ²³Na MRI studies measure $D_{\text{eff}}$ for Na⁺ and Cl⁻ in lean meat at **3–7 × 10⁻¹⁰ m²/s** at refrigerated-to-ambient temperatures (mechanical tumbling boosts $D_{\text{salt}}$ up to 200%). Bulky sugars/acids and lipophilic aromatic VOCs from oil-based marinades penetrate orders of magnitude slower, remaining restricted to a **1–3 mm surface glaze** even after 18 hours.

| Diffusing Solute Class | Effective D_eff in Meat (m²/s) | Modeled Depth @ 1 hr | Modeled Depth @ 4 hr | Modeled Depth @ 12 hr | Modeled Depth @ 24 hr | Empirical Culinary Reality |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **NaCl Ions (Measured MRI low)** | 3.0 × 10⁻¹⁰ | 1.5 mm | 2.9 mm | 5.1 mm | 7.2 mm | Requires 12–24 hr to season a 25 mm (1 in) cut from both faces. |
| **NaCl Ions (Measured MRI high)** | 7.0 × 10⁻¹⁰ | 2.2 mm | 4.5 mm | 7.8 mm | 11.0 mm | Matches ~24 hr for ~1 in dual-face penetration benchmark. |
| **Small Organic Acids / Sugars (Model)** | ~1.0 × 10⁻¹⁰ | 0.8 mm | 1.7 mm | 2.9 mm | 4.2 mm | Acid denatures outer 1–3 mm into a chalky/mushy rind before reaching core. |
| **Hydrophobic Aroma VOCs / Marinades (Model)** | ~1.0 × 10⁻¹¹ | 0.3 mm | 0.5 mm | 0.9 mm | 1.3 mm | Strictly a surface glaze (1–3 mm even after 18 hr immersion). |

#### Dry Brining, Wet Brining, and Curing: Electrostatic Myofibrillar Mechanics

Following slaughter, anaerobic glycolysis drops muscle pH to **5.4–5.8**, landing directly on the isoelectric point (pI ≈ 5.4) of myosin and actin so filaments pack tightly and expel water. Per Offer and Trinick (1983, *Meat Science*), diffusing **chloride ions (Cl⁻)** shield positive charges along the myofibrillar lattice, shifting pI downward and increasing net negative repulsion so myofibrils swell to roughly **twice their original volume**, sharply increasing water-holding capacity (WHC). Above **~300 mM** ionic strength (~1.75% NaCl), myosin depolymerizes and sets upon heating into a moisture-trapping gel.

- **Dry brining (`UO-01`):** 0.75%–1.5% NaCl by raw weight (up to 2.0% thick roasts), chilled uncovered 4–48 hr at 34–40°F to form a dry Maillard-ready pellicle.
- **Wet brining (`UO-02`):** Timed 3.5%–6.0% NaCl by water weight (≤24 hr safety cap at ≤40°F), or **equilibrium wet brine** at 1.2%–1.8% NaCl by *(meat + water)* weight.
- **Curing (`UO-03`):** 2.0%–3.0% NaCl (2.25% benchmark) + **0.25% Prague Powder #1** (6.25% NaNO₂ -> **156 ppm nitrite**; Cure #2 adds ~4% nitrate for dry cures >30 days).

#### Crust Mechanics, Deep-Frying Vapor Barriers, and Steam Management

Crispness arises when the outermost 0.5–3 mm shell dehydrates below **5% moisture** ($a_w < 0.50$) into a brittle glassy solid. During **deep frying (`UO-10`)** at 350–425°F (177–218°C), outward steam flux governed by **Darcy's Law** ($Q_w = \frac{k A \Delta P}{\mu L}$) creates a **hydrodynamic vapor barrier** repelling oil. Synchrotron X-ray tomography demonstrates that **most oil uptake occurs *after* frying during cooling**, when condensing steam inside crust pores creates a partial vacuum sucking surface oil inward. Immediate draining/blotting on an uncovered wire rack breaks this vacuum uptake. In lean bread baking, early steam maximizes oven spring via high latent heat condensation ($h_c$ up to 100,000 W/(m²·K)) and gelatinizes surface starch; venting steam in the second half dehydrates that film into a crisp glossy crust.

---

### 1.3 Macromolecule State Transitions (Quantitative Kinetics)

#### Protein Denaturation, Aggregation, and Coagulation Windows

| Protein Matrix & Specific Subunit | Denaturation / Transition Window (°F / °C) | Physical & Structural Consequence | Culinary Target & Failure Boundary |
| :--- | :---: | :--- | :--- |
| **Cold-Water Fish Myosin** (tuna, salmon, cod, herring) | 90–111°F (32–44°C) | Earliest setting; flesh turns from translucent raw to velvety opaque flakes | Wild/farmed salmon chef pull: **120–130°F (49–54°C)**; whitefish: **130–140°F (54–60°C)**; USDA min: **145°F (62.8°C)** |
| **Fish Sarcoplasmic Proteins / Albumin** | 122–140°F (50–60°C) | Above 140°F (60°C), contracting fibers squeeze unsightly white coagulated albumin onto salmon surfaces | Brief 15-min brine + pulling ≤125–130°F virtually eliminates white albumin squeeze-out |
| **Fish Actin** (cod, salmon, tuna, herring) | 136–172°F (58–78°C) | Complete actin contraction dries fillets into chalky, crumbling flakes | **Hard failure ceiling** for delicate finfish; never exceed 145–150°F |
| **Shellfish** (shrimp, lobster, sea scallops) | 115–138°F (46–59°C) | Tender snap and loose "C"-shape curl at 120–135°F; tight rubbery "O" above 145°F | Scallops: **120–125°F (49–52°C)**; Shrimp: **125–135°F (52–57°C)**; Lobster: **135–138°F (57–59°C)** |
| **Mammalian & Poultry Sarcoplasmic Proteins** (incl. myoglobin) | 104–153°F (40–67°C) | Aggregates into tender interfibrillar gel; myoglobin shifts red → pink → tan-gray near **140°F (60°C)** | Rapid heating preserves redder hue at identical core temp compared to prolonged holds |
| **Mammalian & Poultry Myosin** | 104–136°F (40–58°C; DSC peak 54–58°C) | Lateral sarcomere contraction shifts texture from chewy raw viscoelastic to tender biteable elastic solid | Beef/lamb rare **125°F (52°C)**, med-rare **130–135°F (54–57°C)**; pork whole cut **140–145°F (60–63°C)** |
| **Intramuscular Collagen Shrinkage** | 127–149°F (53–65°C) | Hydrogen bonds break; unrestrained perimysial collagen contracts to 1/4 resting length (~64°C), expelling fluid | Onset of steep cooking moisture loss; tough cuts enter chewy zone unless held long |
| **Mammalian & Poultry Actin & Longitudinal Contraction** | 150–165°F (66–74°C) onset; DSC peak 167–181°F (75–83°C) | Severe longitudinal fiber shrinkage expels 25%–38% moisture; lean cuts turn chalky and dry | **Poultry paradox:** Instant USDA kill is 165°F (dry), whereas holding 5%-fat chicken at **150°F (65.6°C) for 2.8 min** achieves identical 7-log₁₀ safety with juicy myosin-only texture |
| **Egg White — Ovotransferrin** | 142–144°F (61–62°C) | First egg-white protein to denature; turns clear albumen milky and softly thickened | Enables 63–65°C precision sous-vide eggs with custardy barely-set whites |
| **Egg Yolk Proteins** (livetin, phosvitin, lipoproteins) | 149–158°F (65–70°C) | Thickens into silky custard around 65°C, sets fully firm near 70°C (158°F) | Sugar/dairy dilution elevates custard coagulation above 70°C while staying below 84°C scrambling point |
| **Egg White — Ovalbumin** | 176–183°F (80–84°C) | Cross-links into firm, opaque, rubbery solid | Soft-boiled eggs set outer white near ~84°C while insulated center yolk stays <65°C |
| **Dairy Whey Proteins** (BSA, β-Lg, α-La; ~20% of milk protein) | 149–203°F (65–95°C) | Unfolds above 65°C to ~100% by 85–95°C; binds casein micelles | Scalding milk to 180–185°F (82–85°C) strengthens yogurt/bread structure |
| **Dairy Casein Micelles** (~80% of milk protein) | Heat-stable >212°F (100°C); **precipitates at pH 4.6** | Stable to boiling at neutral milk pH; protonation near pH 4.6 collapses stability and curdles instantly | Acid + heat curdles low-fat milk instantly; ≥36% fat heavy cream strongly resists acid curdling |

#### Collagen-to-Gelatin Hydrolysis (Arrhenius Kinetics)

Collagen (triple-helix tropocollagen reinforced by covalent pyridinoline cross-links) hydrolyzes into water-soluble **gelatin** via first-order **Arrhenius kinetics**:

$$k(T) = A \exp\left(-\frac{E_a}{R T}\right)$$

using a 115 kJ/mol wet-meat activation energy benchmark ($R = 8.314\text{ J/(mol}\cdot\text{K)}$): ~132 hr thermally at 140°F (60°C) (accelerated by endogenous collagenases active 113–140°F, peak ~130°F), ~4.0 hr at a classic 195°F (90.6°C) braise, and ~13 min at 250°F (121.1°C) in a 15 psi pressure cooker. Boiling tough cuts at 212°F desiccates muscle fibers before mature collagen liquefies; sub-boiling braising at **185–203°F (85–95°C)** until probe-tender—and holding briskets/shoulders at **145–155°F (63–68°C)** for 1–12 hr—maximizes gelatinous juiciness.

#### Gluten Matrices, Dough Rheology, and Gluten-Free Hydrocolloids

Wheat **gliadins** (extensibility) and **glutenins** (elasticity) hydrate into viscoelastic gluten via autolyse, mechanical mixing/oxidation, lipid shortening, and hygroscopic sugar competition. In gluten-free baking, **xanthan gum** (0.5%–1.0% flour wt, +3.5 g water/g) binds cakes/cookies, whereas **psyllium husk powder** (**3%–5%** sandwich loaves, **4%–6%** flatbreads, **8%–10%** keto; pre-hydrated with 10–15 g water/g) mimics yeasted bread elasticity and is NOT 1:1 interchangeable with xanthan (1 g xanthan ≈ 4–5 g psyllium).

#### Carbohydrates: Starch Gelatinization, Retrogradation, and Pectin Chemistry

| Starch Source | Amylose % | Gelatinization Onset–Peak (°F / °C) | Clarity (Hot / Cold) | Peak Viscosity & Gel Character | Shear, Acid & Prolonged Heat Stability | Freeze-Thaw & Hot-Hold Durability |
| :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **Wheat Flour (Roux)** | ~22%–27% | 138–147°F (59–64°C); full ~194–203°F | Opaque / Opaque | Moderate (needs ~1.5–2× mass vs. pure starch); firm elastic gel | High shear/heat tolerance; dark roux dextrinizes and weakens gel | **Best native starch for hot-holding / steam tables**; poor freeze-thaw |
| **Native Cornstarch** | 22%–27% | 144–158°F (62–70°C); full 203°F (95°C) | Clear / Cloudy matte | High; cools into stiff opaque sliceable gel | Moderate heat stability; **acid inhibits & degrades thickening** | **Fails freeze-thaw** (spongy syneresis); short hot-hold <170°F |
| **Waxy Corn / Waxy Rice** | <2% | ~145–162°F (63–72°C) | Clear / Clear | Moderate-high; cohesive soft non-slicing paste | Native waxy is shear-sensitive; modified waxy resists acid/shear/heat | **Excellent freeze-thaw stability**; minimal retrogradation |
| **Potato Starch** | ~21% | 136–151°F (58–66°C) | Crystal Clear / Clear | **Highest peak viscosity** (10–100 µm granules); glossy/ropy | **Poor prolonged heat & shear stability**—granules burst and thin | Poor steam-table hold; add strictly at finish off-boil |
| **Tapioca Starch (Cassava)** | Low amylose | 126–149°F (52–65°C) | Crystal Clear / Clear | High, glossy viscous fluid; non-slicing | Thins under vigorous stirring or prolonged boiling | **Excellent freeze-thaw stability**; ideal for fruit glazes & frozen sauces |
| **Arrowroot Starch** | Variable | ~140–158°F (60–70°C) | Crystal Clear / Clear | Silky clear glossy coat; softer gel | Low-temp thickening; thins under prolonged boil/shear | Good freeze-thaw stability; poor extended steam-table hold |
| **Rice Grains (Long vs. Med vs. Waxy)** | Long 22–30%; Waxy 0–2% | 154–172°F (68–78°C) | Opaque tender gel | High amylose = fluffy; medium = creamy risotto; waxy = mochi | Cooling drives amylose retrogradation (ideal for dry fried-rice grains) | Refrigerating cooked long-grain rice firms exterior |

**Pectin, Acid & Cations:** Heating plant tissue through **140–158°F (60–70°C)** activates **pectin methylesterase (PME)**, exposing carboxyl groups that bind **Ca²⁺/Mg²⁺** into rigid "egg-box" cross-links. Acid (pH <4.5) protonates pectin and prevents legumes/roots from softening, whereas **1/8 tsp baking soda per cup dried beans** (pH ~8.3–8.5) accelerates softening and **salted bean soaking (~1.4%–1.5% NaCl)** replaces Ca²⁺ with Na⁺, cutting burst beans from **28% down to 5%**.

#### Browning Pathways: Maillard, Caramelization, and Enzymatic Oxidation

- **Maillard Reaction:** Reducing sugar + free amino group -> Amadori rearrangement -> pyrazines/furans + melanoidins. Accelerates >230°F (110°C), peaks **284–330°F (140–165°C)**, shifts to bitter pyrolysis/acrylamide >350°F (176°C). Optimal **$a_w$ 0.60–0.80**; accelerated by **alkaline pH 8.0–10.0**.
- **Caramelization (pure sugar pyrolysis):** Fructose ~230°F (110°C), glucose ~302°F (150°C), sucrose/galactose ~320°F (160°C), maltose ~356°F (180°C). U-shaped pH response (slowest near pH 7).
- **Enzymatic Browning (PPO):** Blocked by pH <4.0, ascorbic acid (pH 2.38), blanching (`UO-18`), or O₂ exclusion.

#### Lipids, Oxidative Stability, and Emulsion Physics

**Smoke Point vs. Oxidative Stability:** De Alzaa et al. (2018) and Casal et al. (2010) proved smoke point tracks trace free fatty acids (FFA), NOT thermal stability. Over 6 hr at 356°F (180°C), polyphenol-rich high-MUFA **extra virgin olive oil (EVOO)** generated the **lowest toxic polar compounds** (<25% commercial discard ceiling), outperforming high-PUFA refined seed oils. Repeated cool-reheat cycles degrade oil faster than continuous frying. For >400°F searing, use ghee, tallow, or verified pure refined avocado oil (noting retail audits found 3 of 22 commercial avocado oils were 100% adulterated soybean oil).

**Emulsions & Stokes' Law:** Creaming velocity obeys:

$$v = \frac{2 g r^2 \Delta \rho}{9 \eta}$$

Hand-whisked droplets ($r = 100\text{ µm}$, $\eta = 1\text{ cP}$) separate at **104.6 mm/min**; high-shear blending ($r = 10\text{ µm}$) drops velocity 100× to **1.05 mm/min**; thickening to $\eta = 100\text{ cP}$ drops velocity to **0.010 mm/min** (10,000× stabilization). Core emulsifiers: egg lecithin, mustard/xanthan (0.1%–0.8%), **sodium citrate** (**3%–4%** of cheese weight + 85%–93% liquid chelates Ca²⁺ off casein), gelatin/pasta starch, and **aquafaba** (protein + saponins stabilizing **30%–40% oil**). Emulsions break via water depletion, protein overheating (>145°F in hollandaise), or rapid fat dumping—rescued by whisking the broken pool drop-by-drop into a fresh **1–2 tsp water or fresh yolk seed** in a clean bowl.

---

## PART II: The Science of Flavor, Taste & Sensory Architecture

### 2.1 Neurobiology & Physics of Flavor Perception

- **Gustation:** Salty (**ENaC**), Sour (**OTOP1**; tracks titratable acidity more than pH alone), Sweet (**T1R2/T1R3**), Bitter (~25 **TAS2R** GPCRs), Umami (**T1R1/T1R3**), **Kokumi** (γ-glutamyl peptides activating **CaSR**), and **Oleogustus** (CD36/GPR120). Sodium selectively suppresses bitterness (cutting urea bitterness 76%) and releases latent sweetness (Breslin & Beauchamp).
- **Umami Synergy (Yamaguchi 1971):**

$$\text{EUC} = \sum a_i b_i + 1218 \left(\sum a_i b_i\right)\left(\sum a_j b_j\right)$$

with $b_{\text{Glu}}=1.0$, $b_{\text{Asp}}=0.077$, $b_{\text{IMP}}=1.0$, **$b_{\text{GMP}}=2.30$** (effective constant 2,801), $b_{\text{XMP}}=0.61$, $b_{\text{AMP}}=0.18$. At 50 mg/100 mL fixed solute, 1:1 MSG:IMP raises EUC 15.7× (786.3 mg MSG-eq, ~7–8× perceived intensity) and 1:1 MSG:GMP raises EUC 35.5× (1,775.9 mg MSG-eq). Kombu + katsuobushi multiplies EUC **15.6×**; tomato + Parmesan + beef Bolognese multiplies EUC **43.6×**.
- **Retronasal Olfaction & Solvent Polarity:** Hydrophobic spice VOCs extract in hot oil (`UO-21`); amphiphilic ethanol (`UO-19`) dissolves dual-polarity esters—and **does not cook off completely** (USDA Release 6 / Augustin et al. 1992: off-heat **85%**, flambé **75%**, overnight **70%**, 15 min **40%**, 30 min **35%**, 1 hr **25%**, 1.5 hr **20%**, 2 hr **10%**, 2.5 hr **5%**). Dissolved salt triggers a **salting-out effect** boosting retronasal aroma release.
- **Chemesthesis:** Capsaicin/piperine (**TRPV1**), AITC mustard/wasabi (**TRPA1**), allicin (**TRPA1**; **alliinase denatures >140°F/60°C**, so 10-min raw crushed rest maximizes allicin), menthol (**TRPM8**, dampens TRPV1/TRPA1 burn), hydroxy-α-sanshool (**KCNK3/9/18** + RA1 vibrotactile buzzing), tannins (salivary PRP precipitation -> astringency), and CO₂ (**CA4**).
- **Thermal Modulation (TRPM5):** Talavera et al. (2005, *Nature*) proved **TRPM5** (downstream of sweet, bitter, umami GPCRs) climbs **3–10×** from 59°F (15°C) to 95°F (35°C). Cold dishes suffer TRPM5 attenuation plus reduced Henry's Law volatility and require higher sweetness, acidity, umami, and aromatics; always taste hot dishes cooled to actual **140–160°F (60–71°C)** serving temperature.

### 2.2 Critical Synthesis & Quantitative Upgrade of Modern Culinary Frameworks

- **Nosrat (*Salt, Fat, Acid, Heat*):** Upgraded to quantitative control envelopes (Salinity 0.8%–1.1% soups/sauces, 0.75%–1.5% dry brine, 1.8%–2.2% bread flour wt, 1.0%–1.5% pasta water; Acid pH 4.0–5.0 savory, 3.0–3.8 vinaigrette, ≤4.6 ferments; Fat ratios 2:1–3:1 vinaigrette, 10%–20% butter mount, 25% sausage; Heat 130–185°F poach, 185–205°F braise, 350–375°F fry, 375–450°F sear).
- **Ruhlman (*Ratio*):** Weight-based mathematical boundary conditions (see `TAB-4.2`).
- **Flavor Pairing Theory (Ahn et al., 2011):** Western cuisines exhibit **shared-volatile pairing** (*Flavor Matrix* / FlavorDB2), whereas **East Asian and Indian cuisines exhibit the exact inverse** (contrasting non-overlapping volatile spectra). Combine shared-volatile substitution with empirical cultural priors (*Flavor Bible*, *Flavor Thesaurus*) and Arielle Johnson's *Flavorama* (4 laws: molecules, patterns, extraction, creation).
- **Cross-Educator Invariants (Chlebowski, Lan Lam/ATK, López-Alt, Ragusea, ChefSteps/Chris Young, Helen Rennie, Pro Home Cooks):** (1) Decouple structural ratio skeleton from cultural flavor slots; (2) clear surface moisture before browning; (3) replace clock times with sensory/thermal gates; (4) layer flavor across solvents/thermal stages; (5) engineer heterogeneous contrast at plating; (6) close the loop tasting at serving temperature.

### 2.3 Closed-Loop Diagnostic Tasting Protocol

| Palate Symptom | Root Chemical / Physical Deficit | Primary Corrective Lever | Quantitative Dosing Bound & Timing |
| :--- | :--- | :--- | :--- |
| **Flat / Dull / Muted** | Insufficient Na⁺ (ENaC/salting-out) OR insufficient H⁺ / TA | Dose **salt first** on test spoon; if salted yet dull, add **bright acid** | Salt +0.1% steps toward 0.8%–1.1%; acid +0.25%–0.5% off-heat (`UO-28`) |
| **Salty Yet Hollow / Thin** | Missing L-glutamate, 5'-IMP/GMP, or kokumi peptides | Add *missing half* of umami synergy (soy/miso/Parmesan/tomato OR shiitake/fish sauce/anchovy) | Fish/soy sauce 0.5%–1.5%; miso off-heat 1%–2%; dried shiitake 0.2%–0.5% |
| **Watery / Weak Body** | Low continuous-phase viscosity (η) | Reduce (`UO-20`), bloom gelatin, mount butter (`UO-24`), or starch slurry (`UO-25`) | Powdered gelatin 0.5%–1.0% (5–10 g/L); cold butter mount 10%–15% off-heat |
| **Sharp / Sour / Angular** | Excess free H⁺ unbuffered | Buffer with fat/cream/butter, trace sugar, or tiny baking soda pinch | Butter/cream 3%–8%; sugar 0.25%–1.0%; baking soda max 0.05%–0.1% |
| **Heavy / Cloying / Rich** | Excess lipid film or sweetness | Deploy sharp volatile acid (citrus/vinegar/pickles), bitter greens, or black pepper/chili | Acid 0.5%–1.5% off-heat (`UO-28`); fresh cracked pepper/zest at plating |
| **Muddy / Stewed** | Delicate monoterpenes boiled off | Layer raw volatiles at plating: torn soft herbs, citrus zest, raw EVOO, raw alliums | Deploy strictly <140°F (<60°C) at plating (`UO-28`) |
| **One-Dimensional** | Homogeneous seasoning/texture causing sensory adaptation | Add heterogeneous contrast: low-$a_w$ crunch, flaky salt, cold condiment | Top crisp garnishes <2 min before service (`PHY-W2`) |
| **Greasy / Broken** | Emulsion coalescence OR fried cooling vacuum | Shear into fresh warm water/yolk seed (`UO-22`/`UO-23`) or 0.1%–0.2% xanthan | Re-emulsification water seed 15–30 g per 250 mL broken sauce |
| **Harsh / Bitter / Scorched** | Pyrolysis >350°F or excess tannins | **Decant cleanly away from burnt pan bottom**; suppress bitterness with Na⁺, fat, trace sugar | +0.1%–0.2% NaCl, 3%–5% cream/butter, 0.25%–0.5% sugar |

---

## PART III: Cooking Without Recipes — Unit Operations, DAG Primitives & Recipe Auditing

### 3.1 Master Taxonomy of Atomic Culinary Unit Operations (UO-01 through UO-30)

- **`UO-01` Dry-Brine:** 0.75%–1.5% NaCl (raw wt; fish 0.5%–0.8%; thick roasts ≤2.0%), 34–40°F uncovered on wire rack 4–48 hr (fish 30–60 min). Gate: matte dry pellicle. Recovery: blot dry if caught in 10–35 min osmotic bead window; cold rinse if >2.0%.
- **`UO-02` Wet-Brine:** Timed 3.5%–6.0% NaCl (water wt) ≤24 hr at ≤40°F (beans ~1.4%–1.5%), OR equilibrium 1.2%–1.8% NaCl by *(meat + water)* weight 12–48 hr. Gate: plumper flesh / smooth bean skins. Recovery: air-dry 4–12 hr before searing; freshen in cold water if over-salted.
- **`UO-03` Cure:** 2.0%–3.0% NaCl (2.25% benchmark) + 0.25% Prague Powder #1 (156 ppm nitrite) or Cure #2 (>30 d dry age), 34–38°F. Gate: firm cured resilience, dry-cured $a_w \le 0.85$. Recovery: **discard if nitrite >200 ppm wet / >625 ppm dry**; vacuum-equalize case hardening.
- **`UO-04` Velveting / Alkaline Pre-Treatment:** 0.25%–0.75% baking soda by meat wt (15–30 min, max 45 min) OR egg-white/cornstarch oil/water pass (275–300°F oil / 185°F water, 30–60 s). Gate: glossy slick coat / opaque exterior film. Recovery: rinse + add acid if over-alkalized (>1%).
- **`UO-05` Precision Geometric Prep & Uniformity Sizing:** Thickness variance ≤±15% ($t \propto L^2$); slice meat against grain; rest crushed raw garlic 10 min for max allicin; separate boards for raw meat vs. RTE produce (discard scarred plastic). Recovery: stagger pan entry by thickness.
- **`UO-06` Sweat:** Pan 212–265°F (<285°F), 5%–10% fat, 0.5%–0.75% salt immediately. Gate: soft hiss, translucent supple aromatics, zero browning. Recovery: splash 1–2 tbsp water to drop pan back to 212°F if scorching.
- **`UO-07` Sauté:** Pan 350–400°F, dry bite-sized pieces, thin oil film, **≤60% floor load**, frequent tossing 15–30 s. Gate: continuous sizzle, golden edges, zero pooled liquid. Recovery: drain liquid, split batches, wipe dry, reheat ≥375°F.
- **`UO-08` Sear:** Dry-brined/blotted surface, high-mass skillet (cast iron, carbon steel, clad SS; NOT PTFE >240°C), pan **375–450°F (190–232°C)**, low-PUFA fat, **≤55% load**. Gate: deep mahogany crust (no black carbon), clean release, golden fond. Recovery: blot & re-sear if pale; drop heat/add butter if fond darkens too fast.
- **`UO-09` Shallow / Pan Fry:** Oil depth 6–12 mm, **325–365°F**, stable oil, flip once crust rigid. Gate: crisp golden shell, wire-rack drain. Recovery: finish raw core in 325°F oven; flash-refry 30–45 s at 375°F if greasy.
- **`UO-10` Deep Fry:** Bone-dry surface, oil **350–375°F** (325°F par-fry / 375–400°F finish), ≥6:1 oil:food ratio, avoid cool-reheat cycles (<25% polar compounds). Gate: bubble endpoint, buoyant float, uncovered wire-rack blot before cooling vacuum. Recovery: dry 200°F convection rack hold.
- **`UO-11` Roast:** Dry surface + 3%–8% oil, dark conductive tray, spaced single layer, **400–475°F (-25°F convection)**, pull 5–15°F early. Gate: caramelized edges, probe-verified pull temp. Recovery: split trays + broil 3–4 min if steamed; drop oven/loose foil if scorching.
- **`UO-12` Reverse-Sear / Low-Temp Equilibrium Roast:** Cuts ≥38 mm (1.5 in) on wire rack, **200–275°F** oven, pull 5–10°F early, rest 10–30 min, flash-sear 45–60 s/side (`UO-08`) or 500°F crisp 5–10 min. Gate: matte dry exterior + edge-to-edge uniform core. Recovery: extend rest before sear to prevent overshoot.
- **`UO-13` Broil / Salamander Char:** Preheated 500–550°F+ infrared element, 5–15 cm rack distance, broiler-safe metal (never Pyrex/PTFE), 1–5 min watch. Gate: blistered glaze/charred tips. Recovery: drop rack 5–10 cm; trim black ash.
- **`UO-14` Braise / Stew:** Phase 1 sear (`UO-08`) + aromatics (`UO-06`) + deglaze (`UO-19`). Phase 2 submerge 50%–75% (braise) or 100% (stew), pin liquid **185–205°F (85–96°C)** (300°F oven, lid cracked 15 mm ajar; NEVER rolling 212°F boil) for 2.5–5 hr (or 15 psi / 250°F pressure). Gate: **zero-resistance probe-tender** (~195–205°F). Recovery: extend gently at 190°F if still tough; cool submerged in gelatinous braising liquid if dry.
- **`UO-15` Simmer / Poach:** Poach **150–180°F** (quivering, zero bubbles); Simmer **185–205°F** (lazy bubbles). Gate: exact probe target (fish 125–135°F, chicken 150°F + 2.8 min), clear stock. Recovery: skim/clarify consommé raft (12:3:1:1) if boiled cloudy.
- **`UO-16` Sous-Vide Equilibrium & Pasteurization:** Vacuum 10–50 mbar, bath ±0.2°F (**≥130°F** if >4 hr), enforce Baldwin/FSIS thickness + lethality tables (e.g., beef 140°F: 1h15m @ 20 mm, 1h30m @ 30 mm, 2h30m @ 40 mm; chuck 135–140°F 24–48 hr; cook-chill ice-bath to ≤41°F, store ≤36.5°F). Gate: dwell complete, 0°F carryover. Recovery: 5-min sealed ice shock + dry thoroughly before flash-sear; cap tender cuts <4 hr.
- **`UO-17` Steam:** Saturated vapor **212°F** (202.4°F @ 5,280 ft), single perforated layer. Gate: emerald greens (2–5 min), open shellfish, translucent dough. Recovery: immediate ice-shock (`UO-18`) at peak green.
- **`UO-18` Blanch & Shock:** ≥6–10:1 boiling salted water (1.0%–1.5% NaCl), 15–30 s herbs / 90–180 s greens -> immediate 32–36°F ice-water shock -> spin/blot dry. Gate: vivid emerald, crisp-tender, cool core (<50°F). Recovery: repurpose over-blanched greens into herb purée (`UO-29`).
- **`UO-19` Deglaze:** Pan 280–350°F (conductive metal, ≤1 tbsp fat, golden fond—NEVER black carbon), 50–250 mL wine/stock/verjus, scrape clean. Gate: clear amber liquid, spotless pan floor. Recovery: discard burnt pan & rebuild with stock + soy/miso/tomato paste.
- **`UO-20` Reduce:** Wide shallow vessel, 200–212°F uncovered, **DO NOT fully salt beforehand**, target 50%–75% (pan glaze) or 30%–50% (cream). Gate: glossy slow bubbles, passes *nappe* spoon test. Recovery: dilute over-salted reduction with unsalted stock/water/cream; whisk cold water into split cream.
- **`UO-21` Bloom / Temper Aromatics:** Whole spices 300–325°F (15–30 s); ground spices/garlic/tomato paste 225–275°F (**30–90 s strictly**); quench immediately with wet ingredients. Gate: intense toasted aroma, brick-red paste, ivory-gold garlic. Recovery: **discard and restart if scorched**.
- **`UO-22` Cold Emulsification:** 65–72°F; vinaigrette 2:1–3:1 + 5%–10% Dijon; mayo 20:1 oil:liquid + yolk; aquafaba 30%–40% oil; stream first 20% oil drop-by-drop or immersion-blend. Gate: opaque glossy viscosity catch. Recovery: whisk broken pool drop-by-drop into 1 tsp warm water or fresh yolk in clean bowl.
- **`UO-23` Warm Emulsification:** 5:1:1 butter:yolk:acidic liquid; sabayon 142–148°F over gentle steam; stream warm butter (130–145°F); **strict hold 135–140°F** (<145°F break). Gate: satin sheen, zero curds. Recovery: strain curds, whisk drop-by-drop into 1 tsp–1 tbsp fresh hot water or yolk.
- **`UO-24` Mount / Monter au Beurre:** Reduced sauce **160–185°F STRICTLY OFF-BOIL**, swirl 10%–25% fridge-cold cubed butter (36–40°F) incrementally. Gate: mirror-glossy opaque *nappe* velvet. Recovery: pull off heat, whisk/blend 1 tbsp cold water or heavy cream; do not re-boil.
- **`UO-25` Roux / Starch Slurry Thickening:** Roux 3:2 flour:fat at 10:1 liquid:roux; slurry 1.5%–3.0% starch in cold water. Cook wheat/cornstarch to 203–212°F (1–2 min); keep potato/tapioca/arrowroot <185°F off-boil; add acid *after* starch sets. Gate: no raw chalkiness, peak clarity/viscosity. Recovery: strain/blend lumps; use wheat roux, modified waxy starch, or 0.1%–0.2% xanthan for acidic hot-holds.
- **`UO-26` Temper Dairy & Egg Matrices:** Whisk 20%–30% hot base into cold bowl to 130–145°F; stream back off-heat; keep eggs <183°F and acid-dairy ≤185°F (use ≥36% heavy cream or sodium citrate in pH <4.8 bases). Gate: smooth velvet, zero curds. Recovery: ice-shock pot bottom, strain fine *chinois*, immersion-blend + cold cream/butter.
- **`UO-27` Rest, Carryover & Thermal Equilibration:** Uncovered warm wire rack (3–5 min fillets, 5–10 min steaks, 15–45 min roasts, 1–12 hr @ 145–155°F BBQ hold). Gate: peak carryover plateau reached and outer pressure subsides. Recovery: cool metal tray to arrest overshoot; 30 s 500°F broiler flash if foil softened crust.
- **`UO-28` Acid-Finish & Volatile Top-Note Deployment:** Off-heat (<160°F / 71°C), iterative +0.25%–0.5% dosing of fresh citrus, vinegars, zest, torn soft herbs, raw EVOO, flaky salt calibrated at serving temp. Recovery: buffer excess acid with butter/cream or 0.25%–0.5% sugar.
- **`UO-29` Purée, Homogenize & Pass:** High-RPM vortex 60–120 s (vented lid; NEVER high-RPM blend starchy potatoes), pass through fine *chinois*/*tamis*, optional 0.2%–0.4% xanthan to block syneresis. Gate: zero grit, no watery halo. Recovery: re-blend with 0.15%–0.25% xanthan or cold butter.
- **`UO-30` Quick-Pickle & Lacto-Fermentation:** Quick pickle 1:1 water to ≥5% vinegar (pH <3.8) + 2%–3% NaCl. Lacto-ferment **2.0%–3.5% NaCl by total *(veg + water)* weight**, anaerobic at 65–72°F 3–21 d until **pH ≤4.6** (typically 3.4–4.0), then chill ≤40°F. Recovery: trim blossom ends + calcium chloride for crispness; **discard batch if fuzzy mold or pH >4.6 after 5 days**.

### 3.2 Deterministic Recipe Physics Diagnostic Rubric (`PHY-*` Rules)

| Category | Rule ID | Deterministic Violation Pattern | Violated Invariant |
| :--- | :--- | :--- | :--- |
| **Thermal & Moisture** | `PHY-T1` | Crowding >60% pan/tray area | Latent heat wall (2,257 kJ/kg) collapses skillet <285°F (`UO-07`/`UO-08`) |
| **Thermal & Moisture** | `PHY-T2` | Searing/roasting wet unblotted food or PTFE >240°C | Surface water pins exterior at 212°F; PTFE fumes >500°F & blocks fond |
| **Thermal & Moisture** | `PHY-T3` | Missing preheat or clock-only doneness | Conduction scales as $t \propto L^2$ |
| **Thermal & Moisture** | `PHY-T4` | Pulling gradient roast *at* final target OR boiling a braise | Ignores +5–15°F carryover (`UO-27`); boiling dries fibers before collagen melts (`UO-14`) |
| **Sequencing & Chemical** | `PHY-C1` | Minced garlic sautéed alongside onions >2 min at ≥150°C | Garlic chars bitter >300°F within 90 s (`UO-21`) |
| **Sequencing & Chemical** | `PHY-C2` | Adding acid (pH <4.6) before legumes/root veg soften | Acid protonates pectin and locks cell walls firm |
| **Sequencing & Chemical** | `PHY-C3` | Boiling low-fat dairy in acid (pH <5.0) OR boiling butter mount | Casein precipitates at pH 4.6 + heat (`UO-26`); boiling splits `UO-24` |
| **Sequencing & Chemical** | `PHY-C4` | Boiling soft herbs/citrus long OR salting mushrooms early on weak heat | Volatilizes monoterpenes (`UO-28`); dumps osmotic water |
| **Structural & Ratio** | `PHY-R1` | Wrong starch ratio, boiling root starch, freezing cornstarch, rinsing risotto rice | Granule rupture/acid thinning; amylose freeze syneresis; stripped amylopectin |
| **Structural & Ratio** | `PHY-R2` | Fully salting *before* 50%–75% reduction OR ambiguous volume salt | Reduction doubles–quadruples NaCl; Morton 4.8 g vs. Diamond Crystal 2.8 g/tsp |
| **Structural & Ratio** | `PHY-R3` | Unemulsified fat overload / pre-shredded cheese without citrate/roux | Casein Ca²⁺ clumping; oil phase inversion |
| **Structural & Ratio** | `PHY-R4` | Flat taste architecture (no acid, single-half umami, no contrast) | Fails cross-modal synergy & triggers sensory adaptation |
| **DAG & Workflow** | `PHY-W1` | Serializing parallelizable prep | Wastes critical path |
| **DAG & Workflow** | `PHY-W2` | Sealing crisp low-$a_w$ crusts in steam or pre-drenching in sauce | Moisture migration plasticizes brittle crust ($a_w > 0.60$) |
| **DAG & Workflow** | `PHY-W3` | Washing raw poultry, Danger Zone >4 hr, failed FSIS lethality, ferment pH >4.6 | 60% sink / 26% salad splash; pathogen/botulism hazard |

#### Worked Audit Case Studies (5 Regression Fixtures)

1. **Pan-Seared Chicken Breast with Shallot-Wine Pan Sauce:** *Flawed:* Rinse 4 breasts, 1 tsp salt, crowd all 4 in 10-in nonstick with EVOO + minced garlic, cook 8 min/side to 170°F, boil wine + broth + butter + 1 tsp salt + parsley 10 min. *Violations:* `PHY-W3`, `PHY-T1`, `PHY-T2`, `PHY-C1`, `PHY-T3`, `PHY-T4`, `PHY-R2`, `PHY-C3`, `PHY-C4`. *Corrected DAG:* `UO-05` (20 mm uniform, no wash) -> `UO-01` (1.0% NaCl) -> `UO-08` (12-in clad SS, 375–400°F, 2 batches ≤55% load, pull 148–150°F) -> `UO-27` (5 min wire-rack rest -> 153–155°F FSIS 7-log cleared) -> `UO-06` shallots + `UO-21` garlic 30 s -> `UO-19`/`UO-20` wine reduce 75% + unsalted stock + 3 g gelatin reduce 50% -> `UO-24` off-heat <180°F 30 g cold butter -> `UO-28` lemon + raw herbs + 0.9% NaCl; sauce plated under sliced chicken (`PHY-W2`).
2. **Red Wine Braised Beef Chuck Roast:** *Flawed:* 3 lb 1-in cubes dumped in 1 pot 5 min, add veg + garlic + raw tomato paste + 2 c wine + 1 c tomatoes + broth + 2 tsp salt, boil tightly covered 75 min. *Violations:* `PHY-T1`, `PHY-T2`, `PHY-C1`, `PHY-C2`, `PHY-C4`, `PHY-T4`, `PHY-R4`. *Corrected DAG:* `UO-05`/`UO-01` (60 mm blocks, 1.25% NaCl) -> `UO-08` (6-qt enameled CI, 400°F, 2–3 batches ≤50% load) -> `UO-06` mirepoix -> `UO-21` 45 g tomato paste + 2 anchovies + garlic 60–90 s -> `UO-19`/`UO-20` 350 mL red wine reduced 60% -> `UO-14` submerge 65%–75% w/ 500 mL stock + soy/porcini, 300°F oven lid 15 mm ajar (liquid 190–200°F) 3–4 hr to zero-resistance probe-tender (~198–203°F) -> `UO-29`/`UO-20`/`UO-27` degrease/reduce glaze, rest meat in glaze 145–155°F -> `UO-28` sherry vinegar + gremolata.
3. **Wild Mushroom & Parmigiano-Reggiano Risotto:** *Flawed:* Rinse Arborio till clear; crowd 1 lb mushrooms + onion + garlic + salt in butter 4 min; dump rice + cold broth + wine, boil covered 20 min untouched; stir pre-shredded Parmesan. *Violations:* `PHY-R1`, `PHY-T1`, `PHY-T2`, `PHY-C1`, `PHY-T3`, `PHY-R3`, `PHY-C3`, `PHY-W2`. *Corrected DAG:* `UO-05` unwashed Carnaroli/Arborio + fresh microplaned 24-mo Parmigiano + 15 g dried porcini steeped in 195–205°F stock (`UO-15`) | Parallel `UO-07` mushrooms seared 2 batches 385°F, salted after crust, held crisp | `UO-06` shallots -> `UO-21` tostatura 2–3 min -> `UO-19` 120 mL wine -> `UO-15` hot stock with controlled shear to *al dente* -> `UO-24` off-heat 165–175°F *mantecatura* 45 g cold butter + 80 g Parmigiano -> `UO-28` lemon + raw herbs + crisp mushrooms on top.
4. **Roasted Brussels Sprouts with Garlic & Lemon:** *Flawed:* 2 lb whole washed sprouts + 1 tbsp EVOO + minced garlic + lemon juice + 1/2 tsp salt piled in 9×13 glass dish @ 350°F 45 min. *Violations:* `PHY-T1`, `PHY-T2`, `PHY-T3`, `PHY-C1`, `PHY-C2`, `PHY-C4`, `PHY-R2`. *Corrected DAG:* `UO-05` halve pole-to-pole, dry thoroughly, preheat 2 dark aluminum sheet pans @ 450°F (425°F conv.) -> toss with 40 g stable oil + 9 g NaCl (~1.0%) ONLY -> `UO-11` cut-side down spaced single layer 15–20 min to deep mahogany -> `UO-21`/`UO-28` off-heat glaze (lemon juice + zest + balsamic/fish sauce + honey + toasted garlic chips + toasted nuts).
5. **Velvety Roasted Tomato-Basil Cream Soup:** *Flawed:* Boil 56 oz crushed tomatoes + raw onion + garlic + 1 c fresh basil + 2 c skim milk + 1/4 c dry cornstarch + broth 30 min; blend briefly. *Violations:* `PHY-C3`, `PHY-R1`, `PHY-C1`, `PHY-C4`, `PHY-R4`. *Corrected DAG:* `UO-06` sweat onion/carrot in 45 g fat -> `UO-21` bloom 45 g tomato paste + garlic 90 s -> `UO-19` optional 30 mL vodka/wine -> `UO-15` simmer tomatoes + stock + Parmesan rind (or porcini) + basil stems @ 195°F 20–25 min -> `UO-29` high-RPM blend 90 s w/ 60 mL EVOO (+ optional sourdough bread or 0.15% xanthan) & pass *chinois* -> `UO-26` off-heat 165–175°F (optional ≤0.05% baking soda) temper 180 mL ≥36% heavy cream (never re-boil) -> `UO-28` calibrate 0.9%–1.0% NaCl @ 155°F + raw basil chiffonade + croutons.

---

## PART IV: Visual Diagrams & Master Quantitative Reference Tables

### DIAG-4.1: Master Culinary Temperature Spectrum (32°F–520°F / 0°C–271°C)

```mermaid
flowchart TD
    Z1["32–41°F / 0–5°C: Cold Hold Safety Zone<br/>FDA Cold Floor <=41°F; Sous-Vide Long Chill <=36.5°F"] --> Z2["41–135°F / 5–57°C: FDA Temperature Danger Zone<br/>Rapid Pathogen Growth; S. aureus CUT <=6 hr 50–130°F<br/>Cold-Water Fish Myosin Sets 90–111°F / 32–44°C"]
    Z2 --> Z3["122–158°F / 50–70°C: Primary Protein & Pectin Band<br/>Meat Myosin 122–136°F; Collagenase Peak 130°F; Alliinase Off >140°F<br/>Collagen Shrinks 127–149°F; Egg Ovotransferrin 142°F / Yolk 149–158°F<br/>PME Ca2+ Firming 131–158°F; FDA Hot Hold >=135°F; Hollandaise 135–140°F"]
    Z3 --> Z4["150–205°F / 66–96°C: Actin Contraction, Gelatin & Starch Band<br/>Actin Moisture Loss >150°F; FSIS Instant Kill: 158°F Beef / 165°F Poultry<br/>Starch Gelatinization 126–172°F; Ovalbumin 183°F; Whey 149–203°F<br/>Active Collagen-to-Gelatin Hydrolysis 180–205°F / 82–96°C"]
    Z4 --> WALL["202.4°F Denver / 212°F Sea Level (94.7–100°C): WATER PHASE-CHANGE WALL<br/>Latent Heat = 2,257 kJ/kg (6.74x Sensible) Pins Wet Surfaces Here"]
    WALL --> Z5["230–356°F / 110–180°C: Browning & Caramelization Band<br/>15 psi Pressure Cooker 250°F (19x Collagen Speed)<br/>Fructose 230°F; PEAK MAILLARD 284–330°F / 140–165°C<br/>Glucose 302°F; Sucrose 320°F; Maltose 356°F; Bitter Pyrolysis >350°F"]
    Z5 --> Z6["350–520°F+ / 177–271°C+: Frying, Searing & Radiative Band<br/>Deep Fry 350–375°F; EVOO Smoke ~375°F; Sear Pan 375–450°F<br/>Peanut/Safflower Smoke 450°F; Broiler / PTFE Hazard >500°F; Avocado Smoke 520°F"]
```

### DIAG-4.2: Flavor Architecture & Closed-Loop Correction Flowchart

```mermaid
flowchart TD
    S1["1. Raw Inputs: Tastants NaCl/Acid/Glu/IMP/GMP, Aromatic Precursors, Lipids/Starches/Chemesthetics"] --> S2["2. Extraction & Reaction: Maillard >285°F, Hot Fat UO-21, Ethanol UO-19, Alliinase <140°F, Ferment UO-30"]
    S2 --> S3["3. Multisensory Brain Integration: Gustation + Retronasal VOCs + Trigeminal + TRPM5 Serving Temp"]
    S3 --> T["CLOSED-LOOP TASTE GATE @ Actual Serving Temp"]
    T -->|"Balanced"| PASS(["PASS: Plate w/ Heterogeneous Texture & Top Notes UO-28"])
    T -->|"Flat"| F1["+0.1% NaCl First -> Then Bright Acid"] --> T
    T -->|"Salty Hollow"| F2["Add Missing Umami Synergy Half Glu OR IMP/GMP"] --> T
    T -->|"Watery"| F3["Reduce UO-20, 0.5–1% Gelatin, or Butter Mount UO-24"] --> T
    T -->|"Heavy/Greasy"| F4["Sharp Acid UO-28 + Trigeminal Lift / Skim Fat"] --> T
    T -->|"Sharp/Bitter"| F5["Decant Burnt Solids; Buffer w/ Fat, +0.1% NaCl, 0.25% Sugar"] --> T
    T -->|"Muddy"| F6["Raw Volatiles <140°F: Soft Herbs, Zest, Raw EVOO"] --> T
```

### DIAG-4.3: Thickening & Emulsion Selection Decision Tree

```mermaid
flowchart TD
    START(["Select Thickener / Emulsion"]) --> Q1{"Service Regime?"}
    Q1 -->|"Frozen & Reheated"| F1["Clear/Acidic: Tapioca, Arrowroot, or Modified Waxy<br/>Dairy/Cheese: 3–4% Sodium Citrate or 0.1–0.3% Xanthan"]
    Q1 -->|"Steam Table Hot-Hold >30 min"| H1["Neutral pH >5.2: Wheat Roux 10:1 or Gelatin Reduction (150–165°F)<br/>Acidic pH <4.8: Veg Purée + 0.15–0.25% Xanthan or Modified Waxy<br/>Butter Emulsion: Insulated 135–139°F Siphon (NO Steam Table)"]
    Q1 -->|"Immediate Service"| A1["Clear Glaze: Arrowroot/Tapioca (acid) or Corn/Potato (neutral)<br/>Pan Sauce: Reduction + 0.5–1% Gelatin + Monter UO-24 <185°F<br/>Cheese: 3–4% Sodium Citrate + 85–93% Liquid<br/>Cold Emulsion: Egg Lecithin 20:1 OR Aquafaba 30–40% Oil"]
```

### DIAG-4.4 & DIAG-4.5: Canonical Recipe-as-DAG Schematics
- **DIAG-4.4:** Pan-Seared Chicken Breast with Shallot-Wine Pan Sauce (`UO-05` -> `UO-01` -> `UO-08` -> parallel `UO-27` rest + `UO-06`/`UO-21`/`UO-19`/`UO-20`/`UO-24`/`UO-28`, with Alcohol-Free verjus branch and Dairy-Free EVOO+xanthan+nutritional-yeast branch).
- **DIAG-4.5:** Red Wine Braised Beef Chuck with Gremolata (`UO-05`/`UO-01` -> `UO-08` -> `UO-06`/`UO-21` -> `UO-19`/`UO-20` -> `UO-14` -> `UO-29`/`UO-20`/`UO-27` -> `UO-28`, with Plant-Based king-oyster + pre-brined lentil + porcini branch and Alcohol-Free pomegranate/cherry + vinegar + black-tea tannin branch).

### TAB-4.1: Salinity % by Weight Reference Table (18 Categories)
*(Scale weights: 1 tsp Diamond Crystal = 2.8 g; Maldon = 2.8 g; Morton kosher = 4.8 g; fine table = 5.5–6.0 g.)*

| Food Category | Target % NaCl | Range | Denominator | g / 1,000 g |
| :--- | :---: | :---: | :--- | :---: |
| Clear Soups & Consommés | 0.85% | 0.50%–1.00% | Finished liquid wt | 8.5 |
| Thick Soups, Stews & Pan Sauces | 0.95% | 0.80%–1.20% | Finished wt (post-reduction) | 9.5 |
| Chilled Soups & Cold Dressings | 1.15% | 1.00%–1.40% | Finished cold wt | 11.5 |
| Dry-Brined Beef, Pork & Poultry | 1.00% | 0.50%–1.50% | Raw trimmed meat wt | 10.0 |
| Dry-Brined Fish & Shellfish | 0.70% | 0.50%–0.85% | Raw fillet wt | 7.0 |
| Ground Meat (Burgers/Meatballs) | 1.25% | 1.00%–1.50% | Raw meat + fat wt | 12.5 |
| Fresh Sausages & Forcemeats | 1.65% | 1.50%–2.00% | Total meat + fat wt | 16.5 |
| Equilibrium Cures (Bacon/Ham) | 2.25% | 2.00%–3.00% | Raw meat wt (+0.25% Cure #1/#2) | 22.5 |
| Timed Wet Brine (Poultry/Pork) | 5.00% | 3.50%–6.00% | Water wt only (≤24 hr) | 50.0 |
| Equilibrium Wet Brine | 1.50% | 1.20%–1.80% | *(Meat + Water)* wt | 15.0 |
| Pasta Boiling Water | 1.00% | 0.50%–1.50% | Water wt (NOT 3.5% sea) | 10.0 |
| Blanching Water (Greens) | 1.25% | 1.00%–1.50% | Water wt | 12.5 |
| Roasted / Sautéed Vegetables | 1.00% | 0.50%–1.25% | Raw trimmed veg wt | 10.0 |
| Cooked Rice & Whole Grains | 0.75% | 0.50%–1.00% | Cooking liquid wt | 7.5 |
| Dried Bean Brining Soak | 1.40% | 1.00%–1.80% | Soaking water wt | 14.0 |
| Lean Yeast Bread Dough | 2.00% | 1.60%–2.40% | **Flour wt** (Baker's %) | 20.0 |
| Sweet Pastry & Custards | 0.40% | 0.25%–0.60% | Total batter/base wt | 4.0 |
| Lacto-Fermented Vegetables | 2.50% | 2.00%–3.50% | Total *(Veg + Water)* wt | 25.0 |

### TAB-4.2: Master Culinary Weight Ratios
- Lean Bread: **5 Flour : 3 Water** (+2% salt, 1% yeast) | Fresh Egg Pasta: **3 Flour : 2 Egg** | Pie Dough (*Pâte Brisée*): **3 Flour : 2 Fat : 1 Water** | Biscuit: **3 Flour : 1 Fat : 2 Liquid** | Shortbread: **3 Flour : 2 Fat : 1 Sugar** | *Pâte à Choux*: **2 Water : 1 Butter : 1 Flour : 2 Egg** | Pound Cake: **1:1:1:1** | Muffin/Quick Bread: **2 Flour : 2 Liq : 1 Egg : 1 Fat** | Crêpe: **1 Liq : 1 Egg : 0.5 Flour** | Popover: **2 Liq : 1 Egg : 1 Flour** | GF Bread Binder: **3%–5% Psyllium** (+10–15 g water/g) or **0.5%–1.0% Xanthan** (cakes) | Bone Stock: **3 Water : 2 Bones** | Consommé: **12:3:1:1** | Roux: **3 Flour : 2 Fat** (**10:1** liq:roux) | Vinaigrette: **3 Oil : 1 Acid** | Mayo: **20 Oil : 1 Liq** (+ yolk; vegan aquafaba 30%–40% oil) | Hollandaise: **5 Butter : 1 Yolk : 1 Acid** | Sodium Citrate Cheese Sauce: **100 Cheese : 85–93 Liq : 3–4 Sodium Citrate** | Baked Custard: **2 Liq : 1 Egg** | Anglaise: **4 Dairy : 1 Yolk : 1 Sugar** | Ganache: **1:1** | Sausage: **3 Meat : 1 Fat** (60:1 salt) | Mousseline: **8 Meat : 4 Cream : 1 Egg**.

### TAB-4.3: Cooking Fats Matrix
- **EVOO** (~375°F smoke; 75–78% MUFA + polyphenols): Highest oxidative stability @ 180°C/6 hr -> `UO-06`, `UO-07`, `UO-09`, `UO-11` ≤400°F, `UO-22`, `UO-28`.
- **Verified Pure Refined Avocado** (~520°F; 68–71% MUFA): High-heat `UO-08`, `UO-10`, `UO-11` >400°F.
- **Ghee / Beef Tallow** (High SFA+MUFA): Premier thermal stability -> `UO-08`, `UO-09`, `UO-10`, `UO-21`, `UO-23`.
- **Whole Butter** (W/O emulsion): `UO-06`, `UO-24`, `UO-25`, baking.
- **Refined Peanut/Safflower** (~450°F): `UO-07`, `UO-09`, `UO-10` (avoid repeated cool-reheat).
- **Canola/Grapeseed/Corn** (400–468°F; high PUFA): `UO-22` cold mayo, short baking; avoid prolonged reuse.
- **Virgin Coconut / Toasted Sesame** (~350°F): Light sauté (coconut) / strictly `UO-28` finish (toasted sesame).
- **Walnut / Flaxseed** (225–320°F): Strictly cold `UO-22`, `UO-28`.

### TAB-4.4: Acid & Umami Synergy Matrix
- **Acids:** Lemon/lime pH 2.0–2.8 (~5% citric); Distilled white vinegar pH 2.4–2.7 (5–7% acetic); Wine/sherry vinegar pH 2.6–3.2 (5–8%); ACV pH 2.8–3.5 (4–5%); Rice vinegar pH 3.0–3.5 (4.2–4.4%); Balsamic pH 2.8–3.2 (≥6%); Buttermilk pH 4.4–4.8 (lactic); Pure 2% solutions: Tartaric 2.17, Malic 2.19, Citric 2.34, Ascorbic 2.38, GDL 2.68, Lactic 3.00.
- **Umami (mg/100 g):** Dried Kombu (Glu 1,260–3,380, bench 2,240); 24-mo Parmigiano (Glu 1,200–1,680); Dried Porcini (Glu 1,140) / Dried Shiitake (Glu 150–1,060, **GMP ~150**); Soy Sauce (Glu 400–1,090); Fish Sauce (Glu 950); Sun-Dried Tomato (Glu 650–1,140; fresh 140–250); Aged Miso (Glu 400–780); Katsuobushi (Glu 30–40, **IMP 470–1,300**); Anchovy/Dried Sardine (Glu 330–480, **IMP ~540**); Fresh Tuna/Mackerel (**IMP 188–215**); Beef/Pork/Chicken (Glu 22–33, **IMP ~185**).

### TAB-4.5: Carryover, Resting & FSIS Pasteurization Benchmarks
- **Salmon (25 mm):** +3°F carryover; pull 120–122°F chef (142°F USDA); rest 3 min.
- **Chicken Breast (20 mm):** +3–5°F; pull 148–150°F -> 153–155°F (5 min rest clears FSIS 7-log: 2.8 min @ 150°F / 48 s @ 155°F).
- **Whole Chicken (425°F):** +5–10°F; pull 155°F breast / 175°F thigh; rest 15–20 min.
- **Beef Steak (25–50 mm):** +5–10°F (1 in) / +10–15°F (2 in high) / +3–5°F (reverse-sear); pull 115–125°F -> 130–135°F.
- **Prime Rib (2–4 kg):** +10–15°F high (up to 25°F) / +5°F low; rest 20–45 min.
- **Pork Loin (1–2 kg):** +15.5°F @ 425°F vs. +6.5°F @ 300°F -> target 145°F + 3 min rest (FSIS 6.5-log = 4 min @ 145°F).
- **Ground Beef/Pork:** Pull 158–160°F -> 160°F (FSIS instant 6.5-log ≥158°F).
- **Braised Chuck / Brisket:** Pull probe-tender 195–203°F; hold 145–155°F 1–12 hr.
- **Sous-Vide (`UO-16`):** **0°F carryover**, zero equilibration rest.

---

## PART V & APPENDIX A: Master Reference Index (`REF-01`–`REF-46`) & Top 15 Debunked Myths

### Reference Registry (`REF-01` to `REF-46`)
- **Tier 1 (Monographs/Textbooks):** `REF-01` McGee *On Food and Cooking* (2004); `REF-02` Myhrvold/Young/Bilet *Modernist Cuisine* (2011); `REF-03` Damodaran & Parkin *Fennema's Food Chemistry* 5th Ed. (2017); `REF-04` Belitz/Grosch/Schieberle *Food Chemistry*; `REF-05` McClements *Food Emulsions* 3rd Ed. (2015); `REF-06` Hervé This *Molecular Gastronomy* (2005); `REF-07` López-Alt *The Food Lab* (2015); `REF-08` López-Alt *The Wok* (2022); `REF-09` ATK *The Science of Good Cooking* (2012); `REF-10` Brenner/Sörensen/Weitz *Science and Cooking* (2020); `REF-11` Jeff Potter *Cooking for Geeks* 2nd Ed. (2015).
- **Tier 2 (Craft, Ratios & Flavor):** `REF-12` Nosrat *Salt, Fat, Acid, Heat* (2017); `REF-13` Ruhlman *Ratio* (2009); `REF-14` CIA *The Professional Chef* 9th Ed. (2011); `REF-15` Pépin *New Complete Techniques* (2012); `REF-16` Page & Dornenburg *The Flavor Bible* (2008); `REF-17` Segnit *The Flavor Thesaurus* (2010/2023); `REF-18` Briscione & Parkhurst *The Flavor Matrix* (2018); `REF-19` Arielle Johnson *Flavorama* (2024); `REF-20` Sharma *The Flavor Equation* (2020) & Redzepi/Zilber *Noma Guide to Fermentation* (2018).
- **Tier 3 (Open Academic, Gov & Datasets):** `REF-21` HarvardX *Science & Cooking*; `REF-22` USDA FoodData Central (**CC0 1.0**); `REF-23` FoodOn Ontology (**CC BY 4.0**); `REF-24` Open Food Facts (**ODbL isolated**); `REF-25` Cooklang / Wikibooks Cookbook / Public Domain Recipes (**CC BY-SA / Unlicense**); `REF-26` Recipe1M+ / RecipeNLG / CulinaryDB (**NON-COMMERCIAL ONLY**); `REF-27` FlavorDB2 (**CC BY-NC-ND**) & FooDB (**CC BY-NC**); `REF-28` Mori et al. (2014) & Yamakata et al. (2020) Recipe Flow Graph Corpus; `REF-29` USDA FSIS Revised Appendices A & B (2021) & FDA Food Code (2022) (**Gov Public Domain**); `REF-30` Baldwin (2010/2012) Sous Vide Conduction & Pasteurization; `REF-31` USDA Nutrient Retention Factors Release 6 / Augustin et al. (1992) Alcohol Retention (**Gov Public Domain**); `REF-32` Tornberg (2005) & Offer & Trinick (1983) Meat Proteins; `REF-33` Yamaguchi (1967/1971) EUC & Umami Information Center; `REF-34` Ahn et al. (2011) Flavor Network; `REF-35` De Alzaa et al. (2018) & Casal et al. (2010) Cooking Oil Stability; `REF-36` Talavera (2005) TRPM5, Chandrashekar (2009) CA4, Hagura (2013) Sanshool, Breslin & Beauchamp (1995/1997) Bitter Suppression; `REF-37` Van Boekel Maillard Kinetics, Ak/Cliver/Kaspar (1994) Cutting Boards, USDA (2019) Poultry Wash Study, CARE v2.0 / RecipeRAG Neuro-Symbolic AI (2025/2026).
- **Tier 4 (Digital Educators):** `REF-38` Chris Young (Combustion Inc.); `REF-39` Lan Lam / ATK *Techniquely*; `REF-40` Ethan Chlebowski / Cook Well; `REF-41` J. Kenji López-Alt; `REF-42` Helen Rennie; `REF-43` Chinese Cooking Demystified; `REF-44` ChefSteps; `REF-45` MinuteFood & ChainBaker; `REF-46` Adam Ragusea, Brian Lagerstrom, Pro Home Cooks.

### Top 15 Debunked Culinary Myths (Powering Physics Auditor Tooltips)
1. **Searing seals in juices** -> False; seared crust is porous and loses more weight (19% vs. 13%). Sear strictly for Maillard flavor.
2. **Resting reabsorbs juices** -> False; matched at identical slicing temp, loss is equivalent. Resting controls carryover & pressure relief.
3. **Alcohol cooks off completely** -> False; flambé retains 75%, 1 hr simmer 25%, 2.5 hr still 5%. Substitute for abstaining guests.
4. **Marinades penetrate deep overnight** -> False; hydrophobic VOCs reach 1–3 mm in 18 hr; only Na⁺/Cl⁻ reach 7–11 mm/24 hr.
5. **EVOO is unsafe for cooking** -> False; smoke point tracks FFA, not stability; EVOO produced the lowest polar compounds over 6 hr @ 180°C.
6. **Cast iron heats evenly** -> False; low k (50 W/m·K) causes hot spots; preheat slowly to equalize high thermal mass (14.9 kJ/m²·K).
7. **Salting beans toughens skins** -> Opposite; Na⁺ displaces Ca²⁺/Mg²⁺, cutting burst beans 28% -> 5%. Withhold acid, not salt.
8. **Never wash mushrooms** -> False; mushrooms absorb ~1 tsp per 4–16 oz even soaked 10–30 min. Rinse, dry, sauté uncrowded.
9. **Salt pasta water like seawater (3.5%)** -> False; 3.5% is inedible and barely raises BP (+0.16°C per 1%). Salt strictly 1.0%–1.5% NaCl.
10. **Add oil + huge pot for pasta** -> False; oil blocks sauce adhesion and excess water dilutes emulsifying starch.
11. **Chicken requires 165°F to be safe** -> False; 150°F held 2.8 min (5% fat) equals identical FSIS 7-log₁₀ *Salmonella* kill without dryness.
12. **Pre-salting raw eggs turns them tough/watery** -> Opposite; salting 5–15 min ahead relaxes coagulation for tender, weep-free curds.
13. **Wash raw chicken in sink** -> Hazard; contaminates 60% of sinks and 26% of salads. Never wash; blot dry with disposable towel.
14. **Plastic boards are cleaner than wood** -> False; deeply knife-scarred plastic cannot be manually sanitized; hardwood is safer when washed/air-dried.
15. **Microwaves cook inside-out at water's resonance** -> False; 2.45 GHz penetrates 5.6–14 mm volumetrically; deeper cores warm via conduction.
