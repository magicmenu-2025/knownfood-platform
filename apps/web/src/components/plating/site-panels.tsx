import Link from "next/link";
import { MythCalloutBadge } from "./pedigree";
import { Diagram } from "./diagram";
export function DietPanel() {
  return (
    <section className="editorial-wrap">
      <h2>Memory care visual contrast & IDDSI dignity</h2>
      <p>
        Measure contrast at both edges of the vessel and check the actual batch
        at serving temperature.
      </p>
      <nav>
        {["KPS-3323", "KPS-3324", "KPS-3325", "KTM-5204"].map((id) => (
          <Link key={id} href={"/specs/stack2/" + id.toLowerCase()}>
            {id}　
          </Link>
        ))}
        <Link href="/plating#case-5">Level 4 case study</Link>
      </nav>
      {["MYTH-P02", "MYTH-P04", "MYTH-P13"].map((id) => (
        <MythCalloutBadge key={id} mythId={id} />
      ))}
    </section>
  );
}
export function PassStation() {
  return (
    <section className="editorial-wrap">
      <h2>Pass-line thermal and CV quality station</h2>
      <Diagram kind="sequence" />
      <p>
        Inspect the rim, record temperature and check steam-table transfer
        before release. Clinical failures create a KNC hold.
      </p>
      <nav>
        {["KPS-3320", "KPS-3321", "KPS-3322", "KKQ-5102"].map((id) => (
          <Link key={id} href={"/specs/stack2/" + id.toLowerCase()}>
            {id}　
          </Link>
        ))}
        <Link href="/plating#cases">Open the pass audit</Link>
      </nav>
    </section>
  );
}
