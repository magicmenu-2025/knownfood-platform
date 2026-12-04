import Link from "next/link";
import { notFound } from "next/navigation";
import { FeedbackForm } from "@/components/specs/feedback";
import { editorialMetadata } from "@/lib/site";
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
    "Comment on Stack 2",
    "Send a comment on the second public-review candidate.",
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
    : r?.title || "The whole stack";
  return (
    <>
      <div className="sp-crumb">
        <Link href="/specs">Specifications</Link>
        <span>/</span>
        <Link href={r ? stack2Url(r.id) + (clause ? "#" + clause : "") : base}>
          {r?.id || "Stack 2"}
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
