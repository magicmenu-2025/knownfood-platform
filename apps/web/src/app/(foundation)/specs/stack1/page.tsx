import Link from "next/link";
import {
  ArrowRight,
  Download,
  BookOpen,
  ClipboardCheck,
  CookingPot,
} from "lucide-react";
import { library, base } from "@/lib/specs";
import { editorialMetadata } from "@/lib/site";
import { Library } from "@/components/specs/library";
export const metadata = editorialMetadata(
  base,
  "Stack 1 · Foundation specifications",
  "Review 67 draft specifications for US institutional foodservice and send clause-specific feedback.",
);
export default function StackOne() {
  return (
    <>
      <div className="sp-crumb">
        <Link href="/specs">Specifications</Link>
        <span>/</span>Stack 1
      </div>
      <div className="sp-hero">
        <div>
          <p className="sp-label">Stack 1 · Open for comment</p>
          <h1>
            Foundation
            <br />
            specifications
          </h1>
          <p className="sp-lead">
            A proposed common language for the food institutions buy, the work
            kitchens do, and the evidence behind each decision.
          </p>
          <div className="sp-actions">
            <a href="#library" className="sp-action">
              Browse the library <ArrowRight size={17} />
            </a>
            <Link href={base + "/comment"}>Give feedback</Link>
          </div>
        </div>
        <div className="sp-cover">
          <div>
            <BookOpen size={28} />
            <span>Review edition</span>
          </div>
          <p>Stack 1</p>
          <small>v0.1 candidate · 4 Dec 2026</small>
        </div>
      </div>
      <p className="sp-note">
        These drafts are open for discussion. This edition grants no product
        listing, facility qualification or clinical authorization.
      </p>
      <section className="sp-section">
        <h2>Where to start</h2>
        <div className="sp-guides">
          <Link href={base + "/khb"}>
            <BookOpen />
            <strong>Understand the rules</strong>
            <span>
              Start with the handbook for decisions, evidence and revisions.
            </span>
          </Link>
          <Link href={base + "/kfs-3110-0001"}>
            <ClipboardCheck />
            <strong>Review a purchase</strong>
            <span>
              Follow a cooked chicken item back to its material and test
              requirements.
            </span>
          </Link>
          <Link href={base + "/recipe-apple"}>
            <CookingPot />
            <strong>Trace a kitchen process</strong>
            <span>Explore the inputs, steps and checks for apple purée.</span>
          </Link>
        </div>
      </section>
      <Library entries={library} />
      <div className="sp-download">
        <Download size={22} />
        <div>
          <strong>Take the definitions offline</strong>
          <p>All 67 versioned JSON records and their citation register.</p>
        </div>
        <a download href="/specifications/stack1/definitions.zip">
          Download ZIP
        </a>
      </div>
    </>
  );
}
