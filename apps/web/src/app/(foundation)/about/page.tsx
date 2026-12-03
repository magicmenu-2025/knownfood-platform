// Render editorial metadata with the deployment runtime SITE_URL.
export const dynamic = "force-dynamic";
import type { Metadata } from "next";
import Link from "next/link";
import { ArrowUpRight, BookOpen, Sprout, Utensils } from "lucide-react";

export const metadata: Metadata = {
  title: "About Knowing Food",
  description:
    "A public-interest home for knowledge about food, recipes and kitchens. Learn about Knowing Food’s mission and intended nonprofit model.",
  alternates: { canonical: "/about" },
};

export default function AboutPage() {
  return (
    <div className="foundation-page">
      <header className="editorial-section">
        <p className="page-kicker">ABOUT KNOWING FOOD</p>
        <h1 className="editorial-title">
          A common foundation.
          <br />
          <em>A better food future.</em>
        </h1>
        <p className="editorial-lead">
          Knowledge about food belongs in more hands. We’re building a shared
          home for understanding what we eat, what we can make, and how food is
          prepared.
        </p>
      </header>

      <section className="editorial-section" aria-labelledby="mission-heading">
        <p className="section-eyebrow">OUR MISSION</p>
        <h2 id="mission-heading" className="section-title">
          Make useful food knowledge easier to find, understand and build on.
        </h2>
        <p>
          Food information is spread across labels, supplier catalogs, recipes,
          research and the everyday experience of kitchens. Bringing those pieces
          together can help people make more informed choices—and help the people
          feeding others put that knowledge to work.
        </p>
        <p>
          Knowing Food’s mission is to advance food knowledge, culinary education
          and informed food choices through the collection, organization and
          sharing of information about food and cooking. The project is designed
          for cooks, dietitians, producers, researchers and developers, across
          purchasing channels and software platforms.
        </p>
      </section>

      <section className="editorial-section" aria-labelledby="three-areas-heading">
        <p className="section-eyebrow">ONE HOME, THREE AREAS OF KNOWLEDGE</p>
        <h2 id="three-areas-heading" className="section-title">
          Keep the connections visible.
        </h2>
        <div className="editorial-grid">
          <article className="editorial-panel">
            <Sprout size={24} aria-hidden="true" />
            <h3>Knowing Food</h3>
            <p>
              What is this food? Product identities, ingredients, nutrition and
              sourcing context help us understand the things we purchase.
            </p>
            <Link className="text-link" href="/food">
              Explore food knowledge <ArrowUpRight size={16} aria-hidden="true" />
            </Link>
          </article>
          <article className="editorial-panel">
            <BookOpen size={24} aria-hidden="true" />
            <h3>Knowing Recipes</h3>
            <p>
              What can we make? Recipes connect ingredients with quantities,
              methods and yields, with room to document versions and improve them.
            </p>
            <Link className="text-link" href="/recipes">
              Explore the recipe commons <ArrowUpRight size={16} aria-hidden="true" />
            </Link>
          </article>
          <article className="editorial-panel">
            <Utensils size={24} aria-hidden="true" />
            <h3>Knowing Kitchens</h3>
            <p>
              How does it work in practice? Culinary processes, equipment and
              documented observations connect recipes with the kitchens using them.
            </p>
            <Link className="text-link" href="/kitchens">
              Explore kitchen knowledge <ArrowUpRight size={16} aria-hidden="true" />
            </Link>
          </article>
        </div>
      </section>

      <section className="editorial-section" aria-labelledby="model-heading">
        <p className="section-eyebrow">A PUBLIC-INTEREST MODEL</p>
        <h2 id="model-heading" className="section-title">
          Shared knowledge, sustained with care.
        </h2>
        <p>
          Knowing Food is being developed around a nonprofit mission. Our intended
          model combines public exploration with paid data services for
          organizations that need higher volumes, curated delivery and support.
          Revenue would support the work of maintaining useful, well-documented
          information.
        </p>
        <p>
          Organizational status, governance appointments and tax-exemption
          information will be published when finalized. We do not represent that
          IRS tax-exempt recognition has been obtained or that contributions are
          tax-deductible.
        </p>
      </section>

      <section className="editorial-section" aria-labelledby="magicmenu-heading">
        <p className="section-eyebrow">KNOWLEDGE AND THE TOOLS THAT USE IT</p>
        <h2 id="magicmenu-heading" className="section-title">
          A foundation many applications can build on.
        </h2>
        <p>
          MagicMenu is a commercial kitchen intelligence platform. Knowing Food’s
          intended role is to steward reusable culinary knowledge; applications
          such as MagicMenu can develop their own planning, optimization and
          execution capabilities on top of it.
        </p>
        <p>
          The project’s public-interest purpose must stand on its own. Formal
          relationships, licenses and intellectual-property arrangements require
          their own agreements. Existing datasets and software retain their
          applicable licenses; presenting them together does not transfer their
          ownership.
        </p>
        <div className="page-actions">
          <Link className="button-primary" href="/contribute">
            Help build the commons <ArrowUpRight size={17} aria-hidden="true" />
          </Link>
          <Link className="button-secondary" href="/transparency">
            Read our principles
          </Link>
        </div>
      </section>
    </div>
  );
}
