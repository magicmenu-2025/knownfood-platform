"use client";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <main className="wrap sub">
      <h1>Catalog unavailable</h1>
      <p>The product service could not complete this request.</p>
      <button onClick={reset}>Try again</button>
    </main>
  );
}
