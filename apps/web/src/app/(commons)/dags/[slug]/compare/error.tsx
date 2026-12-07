"use client";
export default function CompareError({ reset }: { reset: () => void }) {
  return <section className="wrap"><h1>Compare revisions</h1><p role="alert">Recipe revisions are temporarily unavailable.</p><button onClick={reset}>Retry comparison</button></section>;
}
