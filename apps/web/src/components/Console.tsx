"use client";
import { useState } from "react";
import { Copy, Play } from "lucide-react";
async function headers(body: string, key = "") {
  const bytes = new Uint8Array(
    await crypto.subtle.digest("SHA-256", new TextEncoder().encode(body)),
  );
  return {
    "Content-Type": "application/json",
    "x-amz-content-sha256": Array.from(bytes, (b) =>
      b.toString(16).padStart(2, "0"),
    ).join(""),
    ...(key ? { "X-API-Key": key } : {}),
  };
}
export function Console({
  slug,
  apiOrigin,
}: {
  slug: string;
  apiOrigin: string;
}) {
  const [route, setRoute] = useState("search"),
    [query, setQuery] = useState("creamer"),
    [product, setProduct] = useState(slug),
    [body, setBody] = useState('{"items":[{"gtin":"012345678905"}]}'),
    [key, setKey] = useState(""),
    [issued, setIssued] = useState(""),
    [output, setOutput] = useState(""),
    [msg, setMsg] = useState(""),
    [busy, setBusy] = useState(false),
    [running, setRunning] = useState(false);
  const path =
    route === "search"
      ? "search?q=" + encodeURIComponent(query)
      : route === "products"
        ? "products/" + encodeURIComponent(product)
        : "resolve/batch";
  async function issue() {
    setBusy(true);
    setMsg("");
    try {
      const r = await fetch("/api/catalog/keys", {
        method: "POST",
        body: "{}",
        headers: await headers("{}"),
      });
      if (!r.ok) throw Error();
      const data = await r.json();
      setKey(data.api_key);
      setIssued(data.api_key);
    } catch {
      setMsg("Key issuance failed. Please try again.");
    } finally {
      setBusy(false);
    }
  }
  async function run() {
    if (route === "products" && !product.trim()) {
      setOutput("Enter the product slug from a food index product page.");
      return;
    }
    setRunning(true);
    try {
      const batch = route === "batch";
      if (batch) JSON.parse(body);
      const r = await fetch("/api/catalog/" + path, {
        method: batch ? "POST" : "GET",
        body: batch ? body : undefined,
        headers: batch ? await headers(body, key) : {},
      });
      setOutput(
        r.status +
          " " +
          r.statusText +
          "\n" +
          JSON.stringify(await r.json(), null, 2),
      );
    } catch {
      setOutput("Request failed. Check the request and try again.");
    } finally {
      setRunning(false);
    }
  }
  return (
    <>
      <section className="panel">
        <h2>Get a Community API key</h2>
        <p>5,000 calls per month. Copy your key when it appears.</p>
        {issued ? (
          <>
            <code className="key">{issued}</code>
            <button
              type="button"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(issued);
                  setMsg("Key copied.");
                } catch {
                  setMsg("Select the displayed key and copy it.");
                }
              }}
            >
              <Copy size={15} />
              Copy key
            </button>{" "}
            <button
              type="button"
              onClick={() => {
                setIssued("");
                setKey("");
                setMsg("Key hidden.");
              }}
            >
              Hide key
            </button>
            <pre>
              {'curl -H "X-API-Key: $KNOWNFOOD_API_KEY" ' +
                apiOrigin +
                "/v1/keys/usage"}
            </pre>
          </>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void issue();
            }}
          >
            <button disabled={busy}>
              {busy ? "Issuing…" : "Generate free key"}
            </button>
          </form>
        )}
        <p role="status">{msg}</p>
      </section>
      <section className="panel">
        <h2>Food API console</h2>
        <label>
          Endpoint
          <select
            aria-label="Endpoint"
            value={route}
            onChange={(e) => {
              setRoute(e.target.value);
              setOutput("");
            }}
          >
            <option value="search">GET /v1/search</option>
            <option value="products">GET /v1/products/&#123;slug&#125;</option>
            <option value="batch">POST /v1/resolve/batch</option>
          </select>
        </label>
        {route === "batch" ? (
          <>
            <label>
              Request JSON
              <textarea
                value={body}
                onChange={(e) => setBody(e.target.value)}
              />
            </label>
            <label>
              API key
              <input
                type="password"
                autoComplete="off"
                value={key}
                onChange={(e) => setKey(e.target.value)}
              />
            </label>
          </>
        ) : (
          <label>
            {route === "search" ? "Search term" : "Product slug"}
            <input
              value={route === "search" ? query : product}
              placeholder={route === "products" ? "Product slug from a food index page" : undefined}
              onChange={(e) =>
                route === "search"
                  ? setQuery(e.target.value)
                  : setProduct(e.target.value)
              }
            />
          </label>
        )}
        <p>
          <code>
            {route === "batch" ? "POST" : "GET"} /v1/{path}
          </code>
        </p>
        <button type="button" onClick={run} disabled={running}>
          <Play size={15} />
          {running ? "Running…" : "Run request"}
        </button>
        {output && <pre aria-live="polite">{output}</pre>}
      </section>
    </>
  );
}
