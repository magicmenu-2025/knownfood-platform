import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  ClipboardCheck,
  Layers,
  Download,
} from "lucide-react";
import { editorialMetadata } from "@/lib/site";
import { Library } from "@/components/specs/library";
import { stack2Base as base, stack2Library } from "@/lib/stack2";
export const metadata = editorialMetadata(
  base,
  "Stack 2 · Specification system",
  "Review the Foundation’s second candidate stack, including 82 draft specifications and 40 food configurations.",
);
export default function StackTwo() {
  return (
    <>
      <div className="sp-crumb">
        <Link href="/specs">Specifications</Link>
        <span>/</span>Stack 2
      </div>
      <div className="sp-hero">
        <div>
          <p className="sp-label">Stack 2 · Open for comment</p>
          <h1>
            Specification
            <br />
            system
          </h1>
          <p className="sp-lead">
            How do you identify the food you ordered, specify how it should be
            prepared, and check that the result meets your requirements? Explore
            this proposal through 82 documents and 40 food configurations.
          </p>
          <div className="sp-actions">
            <a className="sp-action" href="#library">
              Browse the library <ArrowRight size={17} />
            </a>
            <Link href={base + "/comment"}>Give feedback</Link>
          </div>
        </div>
        <div className="sp-cover sp-cover-two">
          <div>
            <BookOpen size={28} />
            Review edition
          </div>
          <p>Stack 2</p>
          <small>v0.1 · Rev NC · 4 Dec 2026</small>
        </div>
      </div>
      <p className="sp-note">
        All documents are AI-drafted and await curator review. Regulatory
        citations and proposed limits need independent verification. This
        edition grants no conformance or clinical authorization.
      </p>
      <section className="sp-section">
        <h2>Where to start</h2>
        <div className="sp-guides">
          <Link href={base + "/ksp-0001"}>
            <BookOpen />
            <strong>Understand the system</strong>
            <span>See how document numbers, revisions and changes work.</span>
          </Link>
          <Link href={base + "/kfs-3101"}>
            <ClipboardCheck />
            <strong>Compare food configurations</strong>
            <span>
              Follow a chicken breast specification from identity to acceptance.
            </span>
          </Link>
          <Link href={base + "/ksp-0006"}>
            <Layers />
            <strong>Connect a recipe to a process</strong>
            <span>
              See how a recipe step points to the food, process and evidence it
              requires.
            </span>
          </Link>
        </div>
      </section>
      <Library stack={2} entries={stack2Library} />
      <div className="sp-download">
        <Download />
        <div>
          <strong>Downloads and examples</strong>
          <p>
            Read offline, inspect the data schemas or explore synthetic records.
          </p>
        </div>
        <Link href={base + "/resources"}>Open resources →</Link>
      </div>
    </>
  );
}
