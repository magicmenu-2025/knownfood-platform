import { CONTACT_EMAIL, contactHref, SITE_NAME } from "@/lib/site";
// Render editorial metadata with the deployment runtime SITE_URL.
export const dynamic = "force-dynamic";
import type { Metadata } from "next";
import Link from "next/link";
import { BookOpen, FlaskConical, Sprout, PencilLine } from "lucide-react";
import { ContributionForm } from "@/components/contribution-form";

export const metadata: Metadata = {
  title: `Contribute to ${SITE_NAME}`,
  description:
    "Prepare a contribution brief for food information, recipes, kitchen research or corrections. Keep sources and sharing rights clear.",
  alternates: { canonical: "/contribute" },
};

export default function ContributePage() {
  return (
    <div className="editorial editorial-wrap foundation-page py-12 md:py-16">
      <header className="editorial-section">
        <p className="page-kicker eyebrow">CONTRIBUTE</p>
        <h1 className="editorial-title t-h1">
          Bring what you know
          <br />
          <em>to the table.</em>
        </h1>
        <p className="editorial-lead t-lede">
          Send a product label, brand specification or recipe to our intake team. Include the GTIN or SKU, source, revision date and permission to redistribute.</p>
        <a className="btn mt-4" href={contactHref("Brand Spec Intake")}>Email Brand Spec Intake →</a>
        <p>Attach a shareable label or spec to your email to {CONTACT_EMAIL}. Exclude invoice prices, confidential distributor records and personal information.</p>
      </header>

      <section className="editorial-section" aria-labelledby="ways-heading">
        <p className="section-eyebrow eyebrow">MANY WAYS TO HELP</p>
        <h2 id="ways-heading" className="section-title t-h2">Start with the knowledge you can share.</h2>
        <div className="editorial-grid">
          <article className="editorial-panel">
            <Sprout size={24} aria-hidden="true" />
            <h3>Product information</h3>
            <p>
              Help document ingredients, product specifications and sourcing
              context, whether you are a manufacturer, supplier or local producer.
            </p>
          </article>
          <article className="editorial-panel">
            <BookOpen size={24} aria-hidden="true" />
            <h3>Recipes</h3>
            <p>
              Share a recipe you created or are authorized to contribute, including
              its quantities, methods, yield and source information.
            </p>
          </article>
          <article className="editorial-panel">
            <FlaskConical size={24} aria-hidden="true" />
            <h3>Kitchen knowledge</h3>
            <p>
              Document research or measured observations with enough context to
              understand the conditions, result and limitations.
            </p>
          </article>
          <article className="editorial-panel">
            <PencilLine size={24} aria-hidden="true" />
            <h3>Corrections</h3>
            <p>
              Identify a missing source, unclear instruction or product record that
              needs attention. Include a record link and supporting evidence.
            </p>
          </article>
        </div>
        <p className="subtle-note">Planned: API credits for contributors who correct stale or missing product records, including label photos. Not available yet.</p>
      </section>

      <section className="editorial-section" aria-labelledby="brief-heading">
        <p className="section-eyebrow eyebrow">YOUR CONTRIBUTION BRIEF</p>
        <h2 id="brief-heading" className="section-title t-h2">Give your knowledge some context.</h2>
        <p>
          For a structured submission, fill in the fields below and attach the downloaded brief to your intake email.
        </p>
        <p className="subtle-note">
          Include material you are authorized to share. Leave out health
          information, credentials, private employee records and confidential
          commercial terms. Read our{" "}
          <Link className="prose-link" href="/transparency">sources and privacy principles</Link>.
        </p>
        <ContributionForm />
      </section>
    </div>
  );
}
