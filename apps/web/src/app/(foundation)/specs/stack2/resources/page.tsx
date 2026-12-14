import Link from "next/link";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { editorialMetadata } from "@/lib/site";
import { stack2Base as base, stack2ArchiveHash, stack2Records } from "@/lib/stack2";
export const metadata = editorialMetadata(
  base + "/resources",
  "Specification downloads and examples",
  "Download the review documents, inspect schema definitions and explore synthetic validation examples.",
);
const assets = "/specifications/stack2";
const schemas = [
  ["spec", "Specification document"],
  ["kqp", "Qualified product entry"],
  ["kqm", "Qualified site or line"],
  ["kcc", "Certificate of conformance"],
  ["kfa", "First article report"],
  ["knc", "Nonconformance report"],
];
type Example = { label: string; valid: boolean; record: unknown };
export default async function Resources() {
  return (
    <>
      <div className="sp-crumb">
        <Link href="/specs">Specifications</Link>
        <span>/</span>
        <Link href="/specs#library">Library</Link>
        <span>/</span>Resources
      </div>
      <div className="sp-intro">
        <p className="sp-label">Stack 2 · Rev NC</p>
        <h1>Downloads and examples</h1>
        <p>
          Take the {stack2Records.length} draft documents offline in Markdown and JSON, with their
          registry, schemas and synthetic test records.
        </p>
        <div className="sp-actions">
          <a className="sp-action" href={assets + "/definitions.zip"} download>
            Download review ZIP
          </a>
          <a href={assets + "/registry.json"} download>
            Download registry
          </a>
        </div>
      </div>
      <section className="sp-section">
        <h2>Data schemas</h2>
        <p>
          Each schema describes the fields and rules for one record type. The
          examples show both accepted and rejected inputs. All example
          companies, lots, decisions and qualifications are illustrative.
        </p>
        {await Promise.all(
          schemas.map(async ([key, name]) => {
            const url = assets + "/schemas/examples/" + key + ".examples.json";
            const examples: Example[] =
              key === "spec"
                ? []
                : JSON.parse(
                    await readFile(
                      path.join(process.cwd(), "public", url),
                      "utf8",
                    ),
                  );
            return (
              <article key={key} className="sp-clause sp-example">
                <h3>
                  {key.toUpperCase()} · {name}
                </h3>
                <a download href={assets + "/schemas/kff/" + key + ".v1.json"}>
                  Download schema
                </a>
                {examples.length > 0 && (
                  <>
                    {" "}
                    ·{" "}
                    <a download href={url}>
                      Download examples
                    </a>
                    {examples.map((ex, i) => (
                      <details key={i}>
                        <summary>
                          {ex.valid ? "Valid example" : "Invalid example"} ·{" "}
                          {ex.label}
                        </summary>
                        <pre>{JSON.stringify(ex.record, null, 2)}</pre>
                      </details>
                    ))}
                  </>
                )}
              </article>
            );
          }),
        )}
      </section>
      <div className="sp-note">
        <strong>Package provenance</strong>
        <p>
          Source archive <code>KFF-Spec-Stack2-v0.1.zip</code>
        </p>
        <p>
          SHA-256 <code>{stack2ArchiveHash}</code>
        </p>
      </div>
    </>
  );
}

