// The public contract distinguishes each cross-contact state and never infers absence.
const STATES = [
  ["contains", "Contains", "Declared on the label or by the supplier."],
  ["may", "May contain · shared equipment", "Made on equipment that also handles the allergen."],
  ["may", "May contain · shared facility", "Made in a facility that also handles the allergen."],
  ["nii", "Not intentionally included", "Not an ingredient. Cross-contact is not verified."],
  ["free", "Verified free-from", "Affirmative reviewed or brand-attested evidence."],
  ["unknown", "Unknown", "Insufficient data. Never treated as free-from."],
] as const;

export function AllergenStatesTable() {
  return (
    <div className="scroll-x">
      <table className="ktable" style={{ minWidth: "34rem" }}>
        <thead>
          <tr>
            <th>State</th>
            <th>Meaning</th>
            <th style={{ textAlign: "center" }}>Strict</th>
            <th style={{ textAlign: "center" }}>With NII</th>
          </tr>
        </thead>
        <tbody>
          {STATES.map(([state, label, note]) => (
            <tr key={label}>
              <td>
                <span className="flex items-center gap-2">
                  <span aria-hidden="true" className={`state-swatch badge ${state}`} />
                  {label}
                </span>
              </td>
              <td style={{ fontWeight: 400, color: "var(--muted)" }}>{note}</td>
              <td style={{ textAlign: "center" }}>{state === "free" ? "Passes" : "–"}</td>
              <td style={{ textAlign: "center" }}>{state === "free" || state === "nii" ? "Passes" : "–"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
