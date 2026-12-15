import { PlateHeader, Rules, AnchorMatrix } from "@/components/plating/library";
import { Composer } from "@/components/plating/workbench";
import { Diagram } from "@/components/plating/diagram";
import "@/components/plating/plating.css";
import { editorialMetadata } from "@/lib/site";
export const metadata = editorialMetadata(
  "/pairing",
  "Knowing Pairing",
  "Compose five plate roles, test their boundaries and match a beverage to the finished dish.",
);
export default function Page() {
  return (
    <main className="plate-book">
      <PlateHeader
        title="Knowing Pairing"
        summary="Compose five plate roles, test their boundaries and match a beverage to the finished dish."
      />
      <Composer />
      <Diagram kind="boundary" />
      <Rules />
      <AnchorMatrix />
    </main>
  );
}
