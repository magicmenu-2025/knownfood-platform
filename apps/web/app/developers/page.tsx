import { Console } from "@/components/Console";
import { api, origin, type Results } from "@/lib/api";
export const dynamic = "force-dynamic";
export const metadata = { title: "Developers & API" };
export default async function Developers() {
  const sample = await api<Results>("/v1/search?limit=1");
  return (
    <main className="wrap sub">
      <p className="kicker">DEVELOPER PORTAL</p>
      <h1>The KnownFood API</h1>
      <p className="lede">
        Bring product evidence, clinical nutrition and SKU resolution into your
        application.
      </p>
      <div className="tiers">
        {[
          ["Public Web", "$0", "Browse product data sheets"],
          ["Community Free API", "$0", "5,000 calls / month"],
          ["Developer", "$49 / mo", "50,000 calls / month"],
          [
            "Enterprise / Food Operations",
            "Custom",
            "High-volume batch SKU resolution",
          ],
        ].map(([t, p, l]) => (
          <div className="panel" key={t}>
            <h3>{t}</h3>
            <strong>{p}</strong>
            <p>{l}</p>
          </div>
        ))}
      </div>
      <Console slug={sample.results[0]?.slug || ""} apiOrigin={origin()} />
    </main>
  );
}
