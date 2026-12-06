import { SITE_NAME, OWNER_NAME, OWNER_URL, OWNERSHIP_LINE, STATUS_CHANGED_ON } from "@/lib/site";
// Render editorial metadata with the deployment runtime SITE_URL.
export const dynamic = "force-dynamic";
import type { Metadata } from "next";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";

export const metadata: Metadata = {
  title: "Transparency and principles",
  description:
    `${SITE_NAME}’s principles for sources, licenses, evidence, privacy and ownership.`,
  alternates: { canonical: "/transparency" },
};

export default function TransparencyPage() {
  return (
    <div className="editorial editorial-wrap foundation-page py-12 md:py-16">
      <header className="editorial-section">
        <p className="page-kicker eyebrow">TRANSPARENCY & PRINCIPLES</p>
        <h1 className="editorial-title t-h1">
          Trust starts with
          <br />
          <em>being clear.</em>
        </h1>
        <p className="editorial-lead t-lede">
          Useful knowledge carries its context: where it came from, what supports
          it, what remains uncertain, and how it may be used.
        </p>
      </header>

      <section className="editorial-section" aria-labelledby="sources-heading">
        <p className="section-eyebrow eyebrow">01 / SOURCES & RIGHTS</p>
        <h2 id="sources-heading" className="section-title t-h2">Accessible is not a license.</h2>
        <p>
          We distinguish public-domain material, open licenses, direct
          contributions and commercial licenses. Source conditions still matter
          when information is combined, normalized or converted into a graph.
          Individual datasets and software packages retain their own licenses;
          this website does not grant blanket permission to reuse every record.
        </p>
        <p>
          The U.S. Copyright Office distinguishes ingredient lists and simple
          directions from original written expression and photographs. That
          distinction does not settle other contractual or confidentiality
          obligations. Our aim is documented permission and provenance, not an
          assumption that everything online is free to republish.
        </p>
      </section>

      <section className="editorial-section" aria-labelledby="evidence-heading">
        <p className="section-eyebrow eyebrow">02 / EVIDENCE & UNCERTAINTY</p>
        <h2 id="evidence-heading" className="section-title t-h2">Say what a check actually establishes.</h2>
        <p>
          A published source, structural check, recorded kitchen run and specialist
          review answer different questions. Verification should identify its
          scope. A recipe graph that passes a structural check is not thereby
          clinically reviewed or proven safe in every kitchen. Missing information
          remains unknown; an absent allergen declaration is not evidence that an
          allergen is absent.
        </p>
      </section>

      <section className="editorial-section" aria-labelledby="privacy-heading">
        <p className="section-eyebrow eyebrow">03 / PRIVATE RECORDS & SHARED LEARNING</p>
        <h2 id="privacy-heading" className="section-title t-h2">Share knowledge with permission.</h2>
        <p>
          A shared knowledge mission does not make private operational records
          public. Customer information, negotiated prices, individual health
          information and employee records require appropriate protections.
          Research contributions should be authorized, reviewed for privacy and
          confidentiality, and clear about their measurement conditions.
        </p>
      </section>

      <section id="organizational-status" className="editorial-section" aria-labelledby="governance-heading">
        <p className="section-eyebrow eyebrow">04 / OWNERSHIP AND STATUS</p>
        <h2 id="governance-heading" className="section-title t-h2">A company with a public mission.</h2>
        <p>
          {OWNERSHIP_LINE.slice(0, -OWNER_NAME.length)}<a className="prose-link" href={OWNER_URL}>{OWNER_NAME}</a>, a Delaware corporation based in Denver, Colorado. MagicMenu also makes software for professional kitchens. We say so here so that you can weigh it.
        </p>
        <p>{SITE_NAME} is a commercial business. It is not a nonprofit and it is not tax-exempt. Payments to {SITE_NAME} are not charitable contributions.</p>
        <p>Our purpose has not changed. {SITE_NAME} exists to help humanity better understand food and cooking, so that people everywhere are fed better.</p>
        <p>The libraries and the specification are in development. The specification is not an open standard today. Reading a document on this site does not grant a licence to reuse it.</p>
        <small data-status-change-note>Changed <time dateTime={STATUS_CHANGED_ON}>5 December 2026</time>. Earlier versions of this site described {SITE_NAME} as a proposed nonprofit foundation. No foundation was formed.</small>
      </section>

      <section className="editorial-section" aria-labelledby="references-heading">
        <p className="section-eyebrow eyebrow">FURTHER READING</p>
        <h2 id="references-heading" className="section-title t-h2">Go to the original source.</h2>
        <ul className="content-list">
          <li>
            <a className="prose-link" href="https://www.copyright.gov/circs/circ33.pdf">
              U.S. Copyright Office · Works not protected by copyright
              <ArrowUpRight size={16} aria-hidden="true" />
            </a>
          </li>
          <li>
            <a className="prose-link" href="https://fdc.nal.usda.gov/api-guide/">
              USDA FoodData Central · API guide and data licensing
              <ArrowUpRight size={16} aria-hidden="true" />
            </a>
          </li>
          <li>
            <a className="prose-link" href="https://creativecommons.org/licenses/by/4.0/deed.en">
              Creative Commons · Attribution 4.0 International
              <ArrowUpRight size={16} aria-hidden="true" />
            </a>
          </li>
        </ul>
        <p className="subtle-note">
          These references explain particular sources and rules. They do not
          establish that every item in the libraries has the same license or level
          of review.
        </p>
      </section>

      <section className="editorial-section" aria-labelledby="corrections-heading">
        <h2 id="corrections-heading" className="section-title t-h2">Help make the record better.</h2>
        <p>
          Found an error or a missing source? Prepare a contribution brief with the
          record URL, the information in question and supporting evidence. The
          brief stays on your device until you choose to share it.
        </p>
        <Link className="btn" href="/contribute">
          Prepare a correction <ArrowUpRight size={17} aria-hidden="true" />
        </Link>
      </section>
    </div>
  );
}
