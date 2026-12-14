import type { Dag, Evaluation, Handoff, Page, Prep } from "../types/api";
import { presets, type Preset } from "./domain";
export interface Session {
  demo: boolean;
  apiKey: string;
  kitchenMode?: "home" | "commercial";
}
export async function request<T>(
  session: Session,
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  if (session.demo && !path.endsWith("/verify")) {
    const { demoRequest } = await import("./demo");
    return demoRequest(path, body) as Promise<T>;
  }
  if (session.demo) {
    const local = await (
      await import("./demo")
    ).localVerification(path.split("/")[1]);
    if (local) return local as T;
  }
  // Lambda Function URL origin access control signs the bytes CloudFront sends.
  // Serialize once so the body and its UTF-8 SHA-256 digest cannot diverge.
  const raw = body === undefined ? undefined : JSON.stringify(body);
  if (body !== undefined && raw === undefined)
    throw new TypeError("Request body must be JSON serializable");
  const bodyHeaders: Record<string, string> =
    raw === undefined
      ? {}
      : {
          "Content-Type": "application/json",
          "x-amz-content-sha256": Array.from(
            new Uint8Array(
              await crypto.subtle.digest(
                "SHA-256",
                new TextEncoder().encode(raw),
              ),
            ),
            (byte) => byte.toString(16).padStart(2, "0"),
          ).join(""),
        };
  const response = await fetch(
    "/api/" + (session.demo ? "demo" : "platform") + "/v1/" + path,
    {
      method: body === undefined ? "GET" : "POST",
      signal,
      cache: "no-store",
      credentials: "same-origin",
      headers: {
        ...bodyHeaders,
        ...(!session.demo && session.apiKey
          ? { "X-API-Key": session.apiKey }
          : {}),
      },
      body: raw,
    },
  );
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(
      error.detail?.code ??
        (typeof error.detail === "string"
          ? error.detail
          : `Request failed (HTTP ${response.status})`),
    );
  }
  const data = await response.json();
  if (session.demo && data.valid) {
    const tier = (await import("./demo")).demoTier(
      data.revision_id,
      data.effective_trust_tier,
    );
    data.trust_tier = tier;
    data.effective_trust_tier = tier;
  }
  return data as T;
}
export async function catalog(s: Session, query: URLSearchParams) {
  const items: Dag[] = [];
  for (let offset = 0; ; offset += 100) {
    const p = new URLSearchParams(query);
    p.set("limit", "100");
    p.set("offset", String(offset));
    const page = await request<Page<Dag>>(s, "dags?" + p);
    items.push(...page.items);
    if (page.items.length < page.limit) return items;
  }
}
export async function presetToken(s: Session, preset: Preset) {
  if (s.demo) return "fixture." + preset;
  const persona = await request<{ id: string }>(
    s,
    "personas",
    presets[preset].body,
  );
  return (
    await request<{ token: string }>(
      s,
      `personas/${persona.id}/tokens/compile`,
      { audience: "recipe-compiler", ttl_seconds: 900 },
    )
  ).token;
}
export const evaluate = (
  s: Session,
  id: string,
  token: string,
  servings: number,
) =>
  request<Evaluation>(s, "compile/evaluate", {
    dag_revision: id,
    token,
    servings,
  });
export const handoff = (s: Session, body: Handoff) =>
  request<{ id: string; reservation_ref: string; run_graph_id: string }>(
    s,
    "reservations/persona-handoff",
    body,
  );
export const prep = (s: Session, id: string) =>
  request<Prep>(s, `reservations/${encodeURIComponent(id)}/prep-card`);
