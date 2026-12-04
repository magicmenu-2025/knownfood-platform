import Link from "next/link";
import { ArrowRight, BookOpen, Download } from "lucide-react";
import { editorialMetadata } from "@/lib/site";
import { Stack3Search } from "@/components/specs/stack3-search";
import {
  stack3,
  stack3Base,
  stack3Assets,
  commentUrl,
  itemUrl,
  sectionUrl,
} from "@/lib/stack3";
export const metadata = editorialMetadata(
  stack3Base,
  "Stack 3 · Engineering compendium",
  "Explore eight candidate work packages, look up proposed identifiers, and comment on the draft.",
);
export default function StackThree() {
  const packages = stack3.packages.map((p) => ({
    id: p.id,
    title: p.title,
    kind: p.id === "MATRIX" ? "Appendix" : "Work package",
    url: itemUrl(p.id),
    search: p.title + " " + p.id,
  }));
  const sections = stack3.packages
    .filter((p) => p.id !== "MATRIX")
    .flatMap((p) =>
      p.sections.map((s) => ({
        id: "§" + s.id,
        title: s.title,
        kind: "Section",
        url: sectionUrl(p.id, s.id),
        search: s.id + " " + s.title + " " + s.markdown,
      })),
    );
  const refs = stack3.references.map((r) => ({
    id: r.id,
    title: r.title || r.id,
    kind: r.kind,
    url: itemUrl(r.id),
    search: r.id + " " + r.title + " " + r.kind,
  }));
  return (
    <>
      <div className="sp-crumb">
        <Link href="/specs">Specifications</Link>
        <span>/</span>Stack 3
      </div>
      <div className="sp-hero">
        <div>
          <p className="sp-label">Stack 3 · Open for comment</p>
          <h1>
            Engineering
            <br />
            compendium
          </h1>
          <p className="sp-lead">
            Eight work packages propose how to describe foods, evaluate
            evidence, qualify kitchen processes and govern a shared
            specification system.
          </p>
          <div className="sp-actions">
            <a href="#library" className="sp-action">
              Browse the draft <ArrowRight size={16} />
            </a>
            <Link href={commentUrl()}>Give feedback</Link>
          </div>
        </div>
        <div className="sp-cover sp-cover-three">
          <div>
            <BookOpen />
            Review edition
          </div>
          <p>Stack 3</p>
          <small>Public candidate · 4 Dec 2026</small>
        </div>
      </div>
      <p className="sp-note">
        Reviewers are invited to challenge the thresholds, studies,
        qualifications and legal assumptions. Their appearance here establishes
        no verified finding, clinical clearance or approved standard.
      </p>
      <Stack3Search
        items={[...packages, ...refs, ...sections].map((i) => ({
          ...i,
          search: i.search.toLowerCase(),
        }))}
      />
      <div className="sp-download">
        <Download />
        <div>
          <strong>Public review edition</strong>
          <p>
            Includes the work packages, dependency matrix and source provenance.
          </p>
        </div>
        <a download href={stack3Assets + "/compendium.md"}>
          Markdown
        </a>
        <a download href={stack3Assets + "/compendium.json"}>
          JSON
        </a>
      </div>
    </>
  );
}
