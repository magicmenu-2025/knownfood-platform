import Image from "next/image";
import Link from "next/link";
import { ArrowDown, ArrowRight, ArrowUpRight, BookOpen, Database, Fingerprint, HeartHandshake, Leaf, Network, ScanLine } from "lucide-react";

const areas = [
  { number: "01", name: "KnownFood.org", title: "Know what’s in our food.", description: "A clearer picture of ingredients, products and their sources. Across local producers, retail shelves and commercial kitchens.", image: "/tomatoes.jpg", alt: "Fresh tomatoes on the vine", href: "/food", action: "Explore food knowledge", label: "INGREDIENTS · PRODUCTS · SOURCES", Icon: Leaf },
  { number: "02", name: "Knowing Recipes", title: "Give good recipes a shared future.", description: "Culinary knowledge you can trace, understand and build on. Recipes, methods and versions, brought together through LibreKitchen.", image: "/greens.jpg", alt: "A prepared grain bowl with vegetables and greens", href: "/recipes", action: "Enter the recipe commons", label: "RECIPES · METHODS · YIELDS", Icon: BookOpen },
  { number: "03", name: "Knowing Kitchens", title: "Learn from the work of cooking.", description: "Connect processes, equipment and measured outcomes. Turn carefully documented kitchen experience into useful shared knowledge.", image: "/herbs.jpg", alt: "Bow-tie pasta with green sauce and cherry tomatoes", href: "/kitchens", action: "Discover kitchen knowledge", label: "PROCESSES · EQUIPMENT · EVIDENCE", Icon: Network },
];
const principles = [
  { Icon: ScanLine, title: "Follow the source", description: "Keep evidence, provenance and versions close to the information they support." },
  { Icon: Fingerprint, title: "Respect the rights", description: "Bring together public-domain, contributed and licensed material according to its terms." },
  { Icon: Database, title: "Make uncertainty visible", description: "Distinguish documented facts, reviews, inferences and what is still unknown." },
  { Icon: HeartHandshake, title: "Build for the public good", description: "Support useful, reusable knowledge across organizations and applications." },
];

export function FoundationHome() {
  return <div className="foundation-home">
    <section className="foundation-hero foundation-container">
      <div className="foundation-hero-copy">
        <p className="section-eyebrow"><span className="eyebrow-dot" /> A COMMON FOUNDATION FOR FOOD</p>
        <h1>Food knowledge,<br /><em>for the common good.</em></h1>
        <p className="foundation-hero-description">What we eat. What we can make.<br className="desktop-break" /> How we bring it to the table.</p>
        <p className="foundation-hero-detail">One public-interest home for the knowledge that connects our food, our recipes and our kitchens.</p>
        <div className="page-actions"><a className="button-primary" href="#commons">Explore the commons <ArrowDown size={17} /></a><Link className="text-link" href="/about">Our purpose <ArrowUpRight size={16} /></Link></div>
        <div className="foundation-hero-footnote"><Fingerprint size={16} /> Rooted in evidence. Built to be shared.</div>
      </div>
      <figure className="foundation-hero-photo">
        <Image src="/tomatoes.jpg" alt="Three ripe tomatoes connected by their vine, against a warm neutral background" fill priority sizes="(max-width: 760px) 100vw, 47vw" />
        <figcaption><span><Leaf size={16} /> Everything is connected.</span><span>From ingredient to understanding</span></figcaption>
      </figure>
    </section>
    <div className="foundation-purpose-line foundation-container"><span>KNOWLEDGE FOR EVERYONE AT THE TABLE</span><p>For cooks, producers, dietitians, researchers and the people building better food tools.</p></div>
    <section id="commons" className="foundation-container foundation-section">
      <div className="foundation-section-heading"><div><p className="section-eyebrow">ONE MISSION. THREE CONNECTED COMMONS.</p><h2>Better meals begin<br />with better <em>knowledge.</em></h2></div><p>Food information is scattered across labels, supplier catalogs, recipes and the everyday experience of kitchens. We’re bringing those pieces together.</p></div>
      <div className="foundation-areas">{areas.map(({ number, name, title, description, image, alt, href, action, label, Icon }) => <article className="foundation-area" key={name}>
        <Link className="area-photo" href={href} tabIndex={-1} aria-hidden="true"><Image src={image} alt={alt} fill sizes="(max-width: 760px) 100vw, 31vw" /><span className="area-number">{number}</span></Link>
        <div className="area-label"><Icon size={17} /><span>{name}</span></div>
        <h3><Link href={href}>{title}</Link></h3><p>{description}</p><Link className="text-link" href={href}>{action}<ArrowRight size={16} /></Link><span className="area-index">{label}</span>
      </article>)}</div>
    </section>
    <section className="foundation-manifesto"><div className="foundation-container manifesto-layout"><div><p className="section-eyebrow">OUR SHARED PURPOSE</p><h2>Knowledge that travels<br /><em>beyond one vendor.</em></h2></div><div><p>A kitchen should be able to understand an ingredient, compare a product and learn from a recipe without rebuilding its knowledge around every supplier or software system.</p><p className="manifesto-secondary">We’re building a common foundation that many people and applications can use. The sources, permissions and uncertainty should travel with the knowledge.</p><Link className="text-link" href="/about">Read about our mission <ArrowUpRight size={16} /></Link></div></div></section>
    <section className="foundation-container foundation-section foundation-principles">
      <div className="foundation-section-heading"><div><p className="section-eyebrow">A COMMONS WORTH TRUSTING</p><h2>Shared knowledge.<br /><em>Thoughtful stewardship.</em></h2></div><Link className="text-link" href="/transparency">Our approach to trust <ArrowUpRight size={16} /></Link></div>
      <div className="foundation-principle-grid">{principles.map(({ Icon, title, description }) => <article key={title}><Icon size={25} strokeWidth={1.4} /><h3>{title}</h3><p>{description}</p></article>)}</div>
    </section>
    <section className="foundation-explore-band"><div className="foundation-container foundation-explore-layout"><div><p className="section-eyebrow">EXPLORE WHAT’S HERE TODAY</p><h2>A growing commons.<br /><em>A real place to start.</em></h2><p>Browse the food index. Open a recipe graph. Examine the evidence. Help us make the next record better.</p></div><div className="foundation-resource-list">
      <Link href="/search"><span className="resource-number">01</span><span><strong>The food index</strong><small>Products, ingredients and available evidence</small></span><ArrowUpRight size={22} /></Link>
      <Link href="/recipes"><span className="resource-number">02</span><span><strong>The recipe commons</strong><small>LibreKitchen recipes, graphs and revisions</small></span><ArrowUpRight size={22} /></Link>
      <Link href="/kitchens#tools"><span className="resource-number">03</span><span><strong>Kitchen knowledge & tools</strong><small>Protocols, operations and reservation workflows</small></span><ArrowUpRight size={22} /></Link>
      <Link href="/developers"><span className="resource-number">04</span><span><strong>Build with the APIs</strong><small>Food data, recipe contracts and integrations</small></span><ArrowUpRight size={22} /></Link>
    </div></div></section>
    <section className="foundation-container foundation-invitation"><p className="section-eyebrow">THE TABLE GETS BETTER WHEN WE SHARE</p><h2>Bring what you know<br /><em>to the table.</em></h2><p>Product specifications. A well-tested recipe. A useful observation.<br /> Help make food knowledge easier to find, understand and put to work.</p><div className="page-actions"><Link className="button-primary" href="/contribute">Become a contributor <ArrowUpRight size={17} /></Link><Link className="text-link" href="/developers">Build on the commons <ArrowRight size={16} /></Link></div></section>
  </div>;
}
