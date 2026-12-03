"use client";
import { useEffect, useRef, useState } from "react";
import { Check, Copy, Play } from "lucide-react";
const endpoints = {
  food: { label: "Food search", url: "https://api.knownfood.org/v1/search", local: "/api/catalog/search", parameter: "q", placeholder: "tomato" },
  recipes: { label: "Recipe catalog", url: "https://api.librekitchen.org/v1/dags", local: "/api/platform/v1/dags", parameter: "q", placeholder: "chicken" },
  diets: { label: "Diet protocols", url: "https://api.librekitchen.org/v1/diets", local: "/api/platform/v1/diets", parameter: "", placeholder: "" },
};
type Endpoint = keyof typeof endpoints;
export function ApiExplorer({ foodOrigin = "https://api.knownfood.org", recipeOrigin = "https://api.librekitchen.org" }: { foodOrigin?: string; recipeOrigin?: string }) {
  const [endpoint, setEndpoint] = useState<Endpoint>("food"), [query, setQuery] = useState("tomato"), [result, setResult] = useState(""), [status, setStatus] = useState(""), [busy, setBusy] = useState(false), [copied, setCopied] = useState(false);
  const controller = useRef<AbortController | null>(null);
  useEffect(() => () => { controller.current?.abort(); controller.current = null; }, []);
  const selected = { ...endpoints[endpoint], url: endpoint === "food" ? foodOrigin.replace(/\/$/, "") + "/v1/search" : recipeOrigin.replace(/\/$/, "") + (endpoint === "recipes" ? "/v1/dags" : "/v1/diets") };
  const params = selected.parameter && query ? "?" + new URLSearchParams({ [selected.parameter]: query }) : "";
  const example = `curl --request GET '${selected.url}${params}'`;
  async function run() {
    controller.current?.abort();
    const next = new AbortController(); controller.current = next;
    setBusy(true); setStatus("Reading public records…"); setResult("");
    const timeout = setTimeout(() => next.abort(), 22000);
    try { const response = await fetch(selected.local + params, { cache: "no-store", signal: next.signal }); const data = await response.json(); if (controller.current !== next) return; setResult(JSON.stringify(data, null, 2)); setStatus(response.ok ? `HTTP ${response.status} · Public service response` : `HTTP ${response.status} · The service could not complete this request`); }
    catch (error) { if (controller.current === next) setStatus(error instanceof Error && error.name === "AbortError" ? "The request timed out. Please try again." : "The service is unavailable. Please try again later."); }
    finally { clearTimeout(timeout); if (controller.current === next) setBusy(false); }
  }
  async function copy() { try { await navigator.clipboard.writeText(example); setCopied(true); } catch { setStatus("Copy is unavailable in this browser. Select the command to copy it."); } }
  return <div className="foundation-api-explorer"><div className="explorer-controls"><label>Public endpoint<select value={endpoint} onChange={e => { const key = e.target.value as Endpoint; controller.current?.abort(); controller.current = null; setBusy(false); setEndpoint(key); setQuery(endpoints[key].placeholder); setResult(""); setStatus(""); setCopied(false); }}>{Object.entries(endpoints).map(([key, e]) => <option key={key} value={key}>{e.label}</option>)}</select></label>{selected.parameter && <label>Search term<input value={query} maxLength={150} onChange={e => { setQuery(e.target.value); setCopied(false); }} /></label>}<button className="button-primary" type="button" disabled={busy} onClick={run}><Play size={14} />{busy ? "Reading…" : "Run request"}</button></div><div className="explorer-command"><code>{example}</code><button type="button" onClick={copy} aria-label="Copy request command">{copied ? <Check size={16} /> : <Copy size={16} />}{copied ? "Copied" : "Copy"}</button></div><p className="explorer-status" role="status" aria-live="polite">{status || "Try a read-only request against the current public services."}</p>{result && <pre className="explorer-result" tabIndex={0} aria-label="API response">{result}</pre>}</div>;
}
