import Link from "next/link";
import { notFound } from "next/navigation";
import { Download, Link2, MessageSquare } from "lucide-react";
import {
  base,
  bySlug,
  citations,
  definitions,
  families,
  recordUrl,
  type Value,
} from "@/lib/specs";
import { editorialMetadata } from "@/lib/site";

type Props = { params: Promise<{ slug: string }> };
export function generateStaticParams() {
  return definitions.map((r) => ({ slug: r.id.toLowerCase() }));
}
function lookup(slug: string) {
  const record = bySlug.get(slug);
  if (!record) notFound();
  return record;
}
export async function generateMetadata({ params }: Props) {
  const r = lookup((await params).slug);
  return editorialMetadata(
    recordUrl(r.id),
    r.title + " · " + r.id,
    "Read and comment on the Stack 1 candidate definition " + r.id + ".",
  );
}
const readable = (key: string) => key.replaceAll("_", " ");
function DataValue({ value }: { value: Value }) {
  if (value === null) return <span>Unspecified</span>;
  if (Array.isArray(value))
    return value.length ? (
      <ul>
        {value.map((v, i) => (
          <li key={i}>
            <DataValue value={v} />
          </li>
        ))}
      </ul>
    ) : (
      <span>None listed</span>
    );
  if (typeof value === "object")
    return (
      <dl>
        {Object.entries(value).map(([k, v]) => (
          <div key={k}>
            <dt>{readable(k)}</dt>
            <dd>
              <DataValue value={v} />
            </dd>
          </div>
        ))}
      </dl>
    );
  return <span>{String(value)}</span>;
}
export default async function RecordPage({ params }: Props) {
  const r = lookup((await params).slug);
  const comment = base + "/comment?record=" + encodeURIComponent(r.id);
  return (
    <>
      <div className="sp-crumb">
        <Link href="/specs">Specifications</Link>
        <span>/</span>
        <Link href={base}>Stack 1</Link>
        <span>/</span>
        {r.id}
      </div>
      <div className="sp-reader-head">
        <p className="sp-label">
          {families[r.kind]} · Draft {r.rev}
        </p>
        <h1>{r.title}</h1>
        <div className="sp-actions">
          <Link className="sp-action" href={comment}>
            <MessageSquare size={16} /> Comment on this specification
          </Link>
          <a download href={"/specifications/stack1/" + r.id + ".json"}>
            <Download size={16} /> Download JSON
          </a>
        </div>
      </div>
      <div className="sp-reader">
        <aside>
          <strong>On this page</strong>
          <a href="#requirements">Proposed clauses ({r.clauses.length})</a>
          <a href="#data">Supporting data</a>
          {r.deps.length > 0 && <a href="#related">Referenced definitions</a>}
          <Link href={base + "#library"}>← Back to library</Link>
        </aside>
        <article>
          <section id="requirements">
            <h2>Proposed clauses</h2>
            {r.clauses.map((c) => (
              <div className="sp-clause" id={c.id} key={c.id}>
                <h3>
                  <a href={"#" + c.id} aria-label={"Link to clause " + c.id}>
                    <Link2 size={15} /> {c.id}
                  </a>
                </h3>
                <p>{c.text}</p>
                <details>
                  <summary>Method, evidence and sources</summary>
                  <dl className="sp-fields">
                    {Object.entries({
                      Method: c.method,
                      Evidence: c.evidence,
                      "Responsible reviewer": c.owner,
                      "Decision rule": c.decision,
                    }).map(([k, v]) => (
                      <div key={k}>
                        <dt>{k}</dt>
                        <dd>{v}</dd>
                      </div>
                    ))}
                    <div>
                      <dt>Sources</dt>
                      <dd>
                        <ul>
                          {c.sources.map((key) => {
                            const s = citations.get(key)!;
                            return (
                              <li key={key}>
                                {s.url ? (
                                  <a href={s.url}>{s.title} ↗</a>
                                ) : (
                                  <strong>{s.title}</strong>
                                )}{" "}
                                <small>
                                  {s.id} · {s.locator} · {s.status}
                                </small>
                              </li>
                            );
                          })}
                        </ul>
                      </dd>
                    </div>
                  </dl>
                </details>
                <Link
                  className="sp-comment-link"
                  href={comment + "&clause=" + encodeURIComponent(c.id)}
                >
                  Comment on {c.id} →
                </Link>
              </div>
            ))}
          </section>
          <section id="data" className="sp-section">
            <h2>Supporting data</h2>
            <div className="sp-data">
              {Object.entries(r.data).map(([k, v]) => (
                <details key={k}>
                  <summary>{readable(k)}</summary>
                  <DataValue value={v} />
                </details>
              ))}
            </div>
          </section>
          {r.deps.length > 0 && (
            <section className="sp-section" id="related">
              <h2>Referenced definitions</h2>
              <ul className="sp-related">
                {r.deps.map((pin) => {
                  const [id, rev] = pin.split("@");
                  const target = bySlug.get(id.toLowerCase())!;
                  return (
                    <li key={pin}>
                      <Link href={recordUrl(id)}>
                        <span>
                          {id} · {rev}
                        </span>
                        {target.title}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </section>
          )}
        </article>
      </div>
    </>
  );
}
