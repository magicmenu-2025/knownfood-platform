import { editorialMetadata, SITE_NAME } from "@/lib/site";
import { commercialTerms } from "@/lib/food-plans";
import { AllergenStatesTable } from "@/components/allergen-states-table";
export const revalidate = 3600;
export const metadata = editorialMetadata("/legal/data-rights", "Data rights and licensing", `This page describes how ${SITE_NAME} sources, classifies and separates its data. It is a description, not a licence. Your rights to use the data are set by the agreement for your plan.`);

export default function DataRights() {
  return (
    <div className="editorial editorial-wrap foundation-page py-12 md:py-16">
      <header className="editorial-section">
        <p className="eyebrow">DATA RIGHTS &amp; LICENSING</p>
        <h1 className="editorial-title t-h1">Commercial data rights and licensing architecture.</h1>
        <p className="editorial-lead t-lede">This page describes how {SITE_NAME} sources, classifies and separates its data. It is a description, not a licence. Your rights to use the data are set by the agreement for your plan.</p>
      </header>
      <section className="editorial-section">
        <h2 className="t-h2">Four rights classes.</h2>
        <p>Every source is assigned exactly one rights class at intake. Unclassified sources are held outside ingestion.</p>
        <table className="ktable"><thead><tr><th>Rights class</th><th>Description</th></tr></thead>
          <tbody>{[
            ["PUBLIC_DOMAIN_US_GOV", "U.S. government works under 17 U.S.C. § 105."],
            ["PUBLIC_FACTUAL_CLEAN", "Public factual product data with no restriction on reuse."],
            ["BRAND_CONTRIBUTED_COMMERCIAL", "Manufacturer specifications contributed under an explicit licence to publish and transform."],
            ["ODBL_SHARE_ALIKE_ISOLATED", "Share-alike data kept in a separate schema with attribution."],
          ].map(([code, text]) => <tr key={code}><th scope="row" className="break-all">{code}</th><td>{text}</td></tr>)}</tbody>
        </table>
        <a className="prose-link" href="https://www.copyright.gov/circs/circ33.pdf">U.S. Copyright Office circular on works not protected by copyright</a>
      </section>
      <section className="editorial-section">
        <h2 className="t-h2">The share-alike firewall.</h2>
        <p>Commercial records live in <code>canonical_core</code>. Open Food Facts records live in <code>odbl_isolated</code>. No merges, foreign keys, copied evidence, derived fields, union views or shared search indexes cross the boundary. Database checks reject ODbL records in the commercial schema.</p>
        <p>Commercial API database roles have no access to the share-alike schema. The canonical product data sheets and batch resolver query only canonical tables.</p>
        <p>An operator can enable a separate read-only connection for explicit public or free search fallback. Fallback stays off by default. Clients opt in with <code>include_odbl_fallback=true</code>. Attributed results arrive in a dedicated response field.</p>
      </section>
      <section className="editorial-section">
        <h2 className="t-h2">What is never ingested.</h2>
        <p>Private distributor catalogs, proprietary distributor data dumps and customer invoice prices, in any form. Price bands are modeled from public benchmarks.</p>
      </section>
      <section className="editorial-section">
        <h2 className="t-h2">Evidence.</h2>
        <p>Each allergen assessment points to an append-only evidence record with its source, URL, licence, retrieval time, excerpt and checksum.</p>
      </section>
      <section className="editorial-section">
        <h2 className="t-h2">Allergen states.</h2>
        <AllergenStatesTable />
        <p>Missing, blank and unrecognized values are stored as Unknown. ‘Not intentionally included’ and ‘not known’ never become Verified free-from. An absent allergen declaration is not evidence that an allergen is absent.</p>
      </section>
      <section className="editorial-section">
        <h2 className="t-h2">Commercial use.</h2>
        <p>{commercialTerms} Private distributor invoices and contract prices from MagicMenu and other tenants stay outside Knowing.Food. Clinical workflows require human RD verification. FoodOn attribution is retained when ingested under CC BY 4.0.</p>
      </section>
      <section className="editorial-section">
        <h2 className="t-h2">Sources and attribution.</h2>
        <ul className="content-list">
          <li>USDA Agricultural Research Service — FoodData Central. Public domain (CC0).</li>
          <li>USDA Food and Nutrition Service — Child Nutrition label verification reports and Food Buying Guide yields. U.S. government public-domain data.</li>
          <li>U.S. Food and Drug Administration — openFDA food enforcement reports. U.S. government public-domain data.</li>
          <li>USDA Agricultural Marketing Service — Market News price benchmarks. U.S. government public-domain data.</li>
          <li>U.S. Bureau of Labor Statistics — price series. U.S. government public-domain data.</li>
        </ul>
      </section>
      <section className="editorial-section">
        <h2 className="t-h2">Specification.</h2>
        <p>The {SITE_NAME} specification is not an open standard today. We hope to open it once it is proven in real kitchens.</p>
      </section>
    </div>
  );
}
