import Link from "next/link";
export function SourcePedigreePill({ refIds }: { refIds: string[] }) {
  return (
    <span className="plate-cites">
      {refIds.map((id) => (
        <Link key={id} href={"/references#" + id.toLowerCase()}>
          {id}
        </Link>
      ))}
    </span>
  );
}
export function MythCalloutBadge({ mythId }: { mythId: string }) {
  return (
    <Link className="plate-myth" href={"/myths#" + mythId.toLowerCase()}>
      Myth check · {mythId}
    </Link>
  );
}
