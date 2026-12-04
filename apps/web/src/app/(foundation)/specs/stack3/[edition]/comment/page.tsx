import Link from "next/link";
import { notFound } from "next/navigation";
import { FeedbackForm } from "@/components/specs/feedback";
import {
  validStack3Scope,
  stack3Base,
  stack3Edition,
  referencesById,
  packagesById,
  itemUrl,
  sectionsById,
} from "@/lib/stack3";
export const metadata = {
  title: "Comment on Stack 3",
  robots: { index: false },
};
export default async function Comment({
  params,
  searchParams,
}: {
  params: Promise<{ edition: string }>;
  searchParams: Promise<{ record?: string; clause?: string }>;
}) {
  const { record, clause } = await searchParams;
  if (
    (await params).edition !== stack3Edition ||
    !validStack3Scope(record ?? null, clause ?? null)
  )
    notFound();
  const title = record
    ? referencesById.get(record)?.title ||
      packagesById.get(record)?.title ||
      record
    : "The whole compendium";
  return (
    <>
      <div className="sp-crumb">
        <Link href={stack3Base}>Stack 3</Link>
        <span>/</span>
        {record && <Link href={itemUrl(record)}>{record}</Link>} Feedback
      </div>
      <div className="sp-intro">
        <p className="sp-label">Public consultation · Stack 3</p>
        <h1>Give feedback</h1>
        <p>
          Which assumption needs evidence? What would make this proposal more
          useful in practice?
        </p>
      </div>
      <FeedbackForm
        stack={3}
        edition={stack3Edition}
        record={record ?? null}
        clause={clause ?? null}
        title={
          title +
          (clause
            ? " · §" + clause + " " + sectionsById.get(clause)?.title
            : "")
        }
      />
    </>
  );
}
