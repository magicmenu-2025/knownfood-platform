import Link from "next/link";
import { notFound } from "next/navigation";
import { editorialMetadata } from "@/lib/site";
type Props = { params: Promise<{ pending: string }> };
function number(slug: string) {
  if (slug !== "stack2" && slug !== "stack3") notFound();
  return slug.slice(-1);
}
export async function generateMetadata({ params }: Props) {
  const n = number((await params).pending);
  return editorialMetadata(
    "/specs/stack" + n,
    "Stack " + n + " · Forthcoming",
    "This specification stack is awaiting publication.",
  );
}
export default async function Pending({ params }: Props) {
  const n = number((await params).pending);
  return (
    <>
      <div className="sp-crumb">
        <Link href="/specs">Specifications</Link>
        <span>/</span>Stack {n}
      </div>
      <div className="sp-intro">
        <p className="sp-label">Forthcoming</p>
        <h1>Stack {n}</h1>
        <p>
          The Foundation will publish its {n === "2" ? "second" : "third"}{" "}
          candidate set here. Stack 1 is open for public review now.
        </p>
        <Link href="/specs/stack1" className="sp-action">
          Review Stack 1 →
        </Link>
      </div>
    </>
  );
}
