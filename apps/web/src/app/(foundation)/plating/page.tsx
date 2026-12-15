import { PlateHeader, Operations } from "@/components/plating/library";
import { Cases, Labs } from "@/components/plating/workbench";
import {
  SourcePedigreePill,
  MythCalloutBadge,
} from "@/components/plating/pedigree";
import { Diagram } from "@/components/plating/diagram";
import "@/components/plating/plating.css";
import { editorialMetadata } from "@/lib/site";
export const metadata = editorialMetadata(
  "/plating",
  "Knowing Plating",
  "Measure contrast, choose a vessel and trace each plate from the kitchen to the pass.",
);
export default function Page() {
  return (
    <main className="plate-book">
      <PlateHeader
        title="Knowing Plating"
        summary="Measure contrast, choose a vessel and trace each plate from the kitchen to the pass."
      />
      <Cases />
      <Labs />
      <Diagram kind="rheology" />
      <Operations />
      <section id="appetite">
        <h2>Seeing a meal before tasting it</h2>
        <p>
          Visual cues can shape expected flavor. Human studies of the early
          insulin response report inconsistent effects. The rubric uses measured
          optical and service conditions and makes no prediction about a diner’s
          insulin response.
        </p>
        <SourcePedigreePill refIds={["REF-P03"]} />
        <MythCalloutBadge mythId="MYTH-P15" />
      </section>
    </main>
  );
}
