import Link from "next/link";
import { notFound } from "next/navigation";
import { base, bySlug, edition } from "@/lib/specs";
import { FeedbackForm } from "@/components/specs/feedback";
import { editorialMetadata } from "@/lib/site";
export const metadata = {
  ...editorialMetadata(
    base + "/comment",
    "Comment on Stack 1",
    "Send the Foundation a comment about a draft specification.",
  ),
  robots: { index: false },
};
export default async function CommentPage({
  searchParams,
}: {
  searchParams: Promise<{ record?: string; clause?: string }>;
}) {
  const { record, clause } = await searchParams;
  const selected =
    typeof record === "string" ? bySlug.get(record.toLowerCase()) : undefined;
  if (
    (record && !selected) ||
    (clause && !selected?.clauses.some((c) => c.id === clause))
  )
    notFound();
  const back = selected
    ? base + "/" + selected.id.toLowerCase() + (clause ? "#" + clause : "")
    : base;
  return (
    <>
      <div className="sp-crumb">
        <Link href="/specs">Specifications</Link>
        <span>/</span>
        <Link href={back}>{selected?.id || "Stack 1"}</Link>
        <span>/</span>Feedback
      </div>
      <div className="sp-intro">
        <p className="sp-label">Public consultation · Stack 1</p>
        <h1>Give feedback</h1>
        <p>
          What works, what is unclear, and what would you change? The Foundation
          will use comments to compare the candidate stacks.
        </p>
      </div>
      <FeedbackForm
        record={selected?.id || null}
        clause={clause || null}
        title={selected?.title || "The whole stack"}
        edition={edition}
      />
    </>
  );
}
