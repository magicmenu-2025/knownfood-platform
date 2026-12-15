import { PlateHeader, Knowledge } from "@/components/plating/library";

import "@/components/plating/plating.css";
import { editorialMetadata } from "@/lib/site";
export const metadata = editorialMetadata(
  "/references",
  "Evidence index",
  "Trace each operating target to its source, its limitations and the specifications that cite it.",
);
export default function Page() {
  return (
    <main className="plate-book">
      <PlateHeader
        title="Evidence index"
        summary="Trace each operating target to its source, its limitations and the specifications that cite it."
      />
      <Knowledge kind="references" />
    </main>
  );
}
