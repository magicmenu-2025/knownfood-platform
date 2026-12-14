import { PlateHeader, Knowledge } from "@/components/plating/library";

import "@/components/plating/plating.css";
import { editorialMetadata } from "@/lib/site";
export const metadata = editorialMetadata(
  "/myths",
  "Culinary myths",
  "Examine the evidence behind familiar plating rules and see how it changes a kitchen decision.",
);
export default function Page() {
  return (
    <main className="plate-book">
      <PlateHeader
        title="Culinary myths"
        summary="Examine the evidence behind familiar plating rules and see how it changes a kitchen decision."
      />
      <Knowledge kind="myths" />
    </main>
  );
}
