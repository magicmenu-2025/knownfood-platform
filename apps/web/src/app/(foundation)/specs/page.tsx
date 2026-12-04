import Link from "next/link";
import { ArrowRight, BookOpen } from "lucide-react";
import { editorialMetadata } from "@/lib/site";
export const metadata = editorialMetadata(
  "/specs",
  "Specifications for public review",
  "Explore three candidate specification stacks and help shape the final foodservice standards.",
);
export default function Specifications() {
  return (
    <>
      <div className="sp-crumb">
        <Link href="/">Foundation</Link>
        <span>/</span>Specifications
      </div>
      <div className="sp-intro">
        <p className="sp-label">Public consultation</p>
        <h1>Specifications</h1>
        <p>
          How should kitchens, buyers and manufacturers describe food and verify
          it? We’re sharing three proposed sets of standards for public input
          before choosing a final set.
        </p>
      </div>
      <div className="sp-stacks">
        {[1, 2, 3].map((n) => (
          <Link
            className={"sp-stack-card " + (n < 3 ? "sp-featured" : "")}
            href={"/specs/stack" + n}
            key={n}
          >
            <div className="sp-card-top">
              <BookOpen size={23} />
              <span>{n < 3 ? "Open for comment" : "Forthcoming"}</span>
            </div>
            <h2>Stack {n}</h2>
            <p>
              {n === 1
                ? "Foundation specifications for US institutional foodservice. Read the draft and comment on a specific clause or the whole proposal."
                : n === 2 ? "A document-based proposal for food configurations, processes, test methods and qualifications. Review the draft section by section." : "This candidate set will be available here when released for review."}
            </p>
            <strong>
              {n < 3 ? "Explore the draft" : "View status"}{" "}
              <ArrowRight size={17} />
            </strong>
          </Link>
        ))}
      </div>
    </>
  );
}
