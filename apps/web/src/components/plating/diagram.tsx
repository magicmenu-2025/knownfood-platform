"use client";
import { useEffect, useId, useState } from "react";
const charts = {
  sequence:
    "sequenceDiagram\n participant Chef\n participant Pair as Pairing API\n participant Pass as Plating API\n Chef->>Pair: Compose slots and audit boundaries\n Pair-->>Chef: Pairing score and substitutions\n Chef->>Pass: Final physical states and vessel inventory\n Pass-->>Chef: Vessel and terminal DAG\n Chef->>Pass: Calibrated pass measurements\n Pass-->>Chef: Release or KNC hold",
  rheology:
    "flowchart TD\n A[Measure sauce at serving temperature] --> B{Clinical mode?}\n B -->|Yes| C[Check IDDSI level and bedside tests]\n B -->|No| D{Crisp boundary?}\n D -->|Thin sauce| E[PO-15 tableside]\n D -->|Isolated| F{Yield stress and geometry}\n F --> G[PO-12 pool]\n F --> H[PO-05 swoosh]\n F --> I[PO-13 dots]\n F --> J[PO-04 plinth]\n F --> K[PO-06 dam]\n F --> L[PO-14 oil]\n C --> M[PO-24 smooth puree]\n C --> N[PO-25 minced and moist]",
  boundary:
    "flowchart TD\n A[Identify component contacts] --> B{Marine lipids and iron?}\n B -->|Yes| C[AP-01 substitute low-iron bridge]\n B -->|No| D{Acid or pigment transfer?}\n D -->|Yes| E[AP-04 to AP-06 isolate]\n D -->|No| F{Wet crisp or hot cold contact?}\n F -->|Yes| G[AP-07 or AP-08 separate]\n F -->|No| H[Check texture, fat and competing sauces]",
};
export function Diagram({ kind }: { kind: keyof typeof charts }) {
  const id = useId().replace(/[^a-zA-Z0-9]/g, ""),
    [svg, setSvg] = useState("");
  useEffect(() => {
    let alive = true;
    import("mermaid")
      .then(async ({ default: m }) => {
        m.initialize({
          startOnLoad: false,
          securityLevel: "strict",
          theme: "neutral",
        });
        const r = await m.render("plate" + id, charts[kind]);
        if (alive) setSvg(r.svg);
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [id, kind]);
  return (
    <figure>
      {svg ? (
        <div
          aria-label={kind + " decision diagram"}
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      ) : (
        <pre>{charts[kind]}</pre>
      )}
    </figure>
  );
}
