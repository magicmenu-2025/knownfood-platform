import { editorialMetadata, SITE_NAME, contactHref } from "@/lib/site";
import Link from "next/link";
export const dynamic = "force-dynamic";
export const metadata = editorialMetadata("/brands", "For brands and co-packers", `Send your product specifications once. ${SITE_NAME} publishes them as product data sheets and through the API, with your attribution.`);

export default function Brands() {
  return (
    <div className="editorial editorial-wrap foundation-page py-12 md:py-16">
      <header className="editorial-section">
        <p className="eyebrow">FOR MANUFACTURERS &amp; CO-PACKERS</p>
        <h1 className="editorial-title t-h1">Direct Manufacturer &amp; Co-Packer Spec Syndication</h1>
        <p className="editorial-lead t-lede">Send your product specifications once. {SITE_NAME} publishes them as product data sheets and through the API, with your attribution.</p>
      </header>
      <div className="editorial-grid">
        <article className="editorial-panel">
          <h2>What you contribute.</h2>
          <p>Product facts under an explicit licence: identifiers, pack hierarchy, ingredients, allergen statements and nutrition.</p>
        </article>
        <article className="editorial-panel">
          <h2>How it is handled.</h2>
          <p>Contributed records carry the rights class <code className="break-all">BRAND_CONTRIBUTED_COMMERCIAL</code>, and attribution travels with the record. Partnerships never influence a nutrition, safety or suitability assessment.</p>
        </article>
        <article className="editorial-panel">
          <h2>Where it goes.</h2>
          <p>Product data sheets on this site and the {SITE_NAME} API, which software used in kitchens can read, including MagicMenu.</p>
        </article>
      </div>
      <p className="mt-8">Email your verified product specifications to map SKUs to neutral KFS specifications. After review, earn a Verified badge and syndicate to MagicMenu and partner platforms. Basic claim $0. Pro $249–$599/month. The program targets approximately 90% lower syndication costs than legacy GDSN pools.</p>
      <div className="page-actions">
        <a className="btn" href={contactHref(`${SITE_NAME} brand data`)}>Submit brand specifications by email</a>
        <Link className="prose-link" href="/contribute">Brand spec intake</Link>
      </div>

    </div>
  );
}
