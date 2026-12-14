import Link from "next/link";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { ArrowRight, BookOpen, ClipboardCheck, Download, Layers } from "lucide-react";
import { SpecExplorer } from "@/components/specs/explorer";
import { SITE_NAME, editorialMetadata } from "@/lib/site";
import { downloadStem, stack2Records } from "@/lib/stack2";
export const metadata = editorialMetadata("/specs", "Specifications", "Explore draft specifications and 40 food configurations. Search food requirements, processes, test methods and kitchen qualifications.");
export default async function Specifications() {
  const entries = await Promise.all(stack2Records.map(async (record) => ({
    id: record.id, title: record.title, family: record.family, summary: record.summary,
    sections: record.sections.length, configs: record.configs,
    text: (await readFile(path.join(process.cwd(), "public", downloadStem(record.id) + ".md"), "utf8"))
      .replace(/[#*`|_]/g, "").replace(/\s+/g, " "),
  })));
  return <>
    <nav className="sp-crumb" aria-label="Breadcrumb"><Link href="/">{SITE_NAME}</Link><span aria-hidden="true">/</span><span>Specifications</span></nav>
    <div className="sp-hero">
      <div className="rise">
        <p className="sp-label"><span className="sp-live-dot" /> Specifications</p>
        <h1>Shared standards.<br /><span className="grad">Better food.</span></h1>
        <p className="sp-lead">A common language for the food we buy, the processes we use, and the evidence we trust.</p>
        <p className="sp-hero-description">Explore the {SITE_NAME} specification system for commercial kitchens. From a food’s identity to its preparation and verification, every requirement has a place.</p>
        <div className="sp-actions"><a className="sp-action" href="#library">Explore specifications <ArrowRight size={18} /></a><Link href="/references">Evidence index</Link><Link href="/myths">Myth checks</Link><Link href="/specs/stack2/khb-0004">Gastrophysics handbook</Link><Link href="/specs/monograph">Culinary physics monograph</Link><Link href="/specs/stack2/ksp-0001">How the system works <ArrowRight size={17} /></Link></div>
      </div>
      <div className="sp-system-label rise rise-2">
        <div className="sp-system-top"><BookOpen size={23} /><span>{SITE_NAME}</span></div>
        <p className="sp-system-title">Specification<br />system</p>
        <div className="sp-system-edition"><span>Stack 2</span><span>v0.1 / Rev NC</span></div>
        <dl><div><dt>Draft documents</dt><dd>{stack2Records.length}</dd></div><div><dt>Food configurations</dt><dd>40</dd></div><div><dt>Document families</dt><dd>7</dd></div></dl>
        <p className="sp-system-foot"><span className="sp-live-dot" /> Draft for review</p>
      </div>
    </div>
    <nav className="sp-section-nav" aria-label="Specification navigation"><a href="#library">Browse & search <ArrowRight size={15} /></a><a href="#start">Where to start</a><Link href="/specs/stack2/resources">Downloads & schemas</Link><Link href="/specs/stack2/comment">Give feedback</Link></nav>
    <SpecExplorer entries={entries} />
    <section id="start" className="sp-section sp-start"><div className="sp-section-heading"><div><p className="sp-label">A path through the system</p><h2>Start with a question.</h2></div></div>
      <div className="sp-guides">
        <Link href="/specs/stack2/ksp-0001"><BookOpen /><strong>How does it fit together?</strong><span>Start with document types, identifiers, revisions and evidence.</span><span className="sp-guide-link">Understand the system <ArrowRight size={16} /></span></Link>
        <Link href="/specs/stack2/kfs-3101"><ClipboardCheck /><strong>What exactly am I buying?</strong><span>Follow a chicken breast specification from identity to acceptance.</span><span className="sp-guide-link">Explore a food specification <ArrowRight size={16} /></span></Link>
        <Link href="/specs/stack2/ksp-0006"><Layers /><strong>How do I put it to work?</strong><span>Connect recipe steps to foods, processes and the evidence they require.</span><span className="sp-guide-link">Connect a recipe to a process <ArrowRight size={16} /></span></Link>
      </div>
    </section>
    <div className="sp-download"><Download size={25} /><div><strong>Take the knowledge with you.</strong><p>Markdown, JSON, schemas and synthetic examples in one place.</p></div><Link href="/specs/stack2/resources">Open resources <ArrowRight size={17} /></Link></div>
    <p className="sp-note sp-review-note">Stack 2 · v0.1 · Rev NC · 4 Dec 2026. All documents are AI-drafted and await curator review. Regulatory citations and proposed limits need independent verification. This edition grants no conformance or clinical authorization. Not an open standard today. Reading these drafts does not grant a licence to reuse them.</p>
  </>;
}
