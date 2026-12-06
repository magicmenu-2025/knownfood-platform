import Link from "next/link";
import { notFound } from "next/navigation";
import { FeedbackForm } from "@/components/specs/feedback";
import { SITE_NAME, editorialMetadata } from "@/lib/site";
import {
  stack2Base as base,
  stack2Edition,
  stack2Record,
  stack2Url,
  validStack2Scope,
} from "@/lib/stack2";
export const metadata = {
  ...editorialMetadata(
    base + "/comment",
    "Comment on a specification",
    `Send feedback on the ${SITE_NAME} specification system.`,
  ),
  robots: { index: false },
};
export default async function Comment({
  searchParams,
}: {
  searchParams: Promise<{ record?: string; clause?: string }>;
}) {
  const { record, clause } = await searchParams;
  if (!validStack2Scope(record ?? null, clause ?? null)) notFound();
  const r = record ? stack2Record.get(record.toLowerCase()) : undefined;
  const section = r?.sections.find((s) => s.id === clause);
  const title = section
    ? r?.title + " · " + section.title
    : r?.title || "The specification system";
  return (
    <>
      <div className="sp-crumb">
        <Link href="/specs">Specifications</Link>
        <span>/</span>
        <Link href={r ? stack2Url(r.id) + (clause ? "#" + clause : "") : "/specs"}>
          {r?.id || "Library"}
        </Link>
        <span>/</span>Feedback
      </div>
      <div className="sp-intro">
        <p className="sp-label">Public consultation · Stack 2</p>
        <h1>Give feedback</h1>
        <p>
          Which requirement works in practice? Where would you change a
          definition, a test or the evidence it calls for?
        </p>
      </div>
      <FeedbackForm
        stack={2}
        record={r?.id ?? null}
        clause={clause ?? null}
        title={title}
        edition={stack2Edition}
      />
    </>
  );
}

