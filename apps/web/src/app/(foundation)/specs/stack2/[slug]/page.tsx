import {SourcePedigreePill, MythCalloutBadge} from "@/components/plating/pedigree";
import {edition} from "@/components/plating/edition";
import Link from "next/link";
import { ReaderNav } from "@/components/specs/reader-nav";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { notFound, permanentRedirect } from "next/navigation";
import { Download, Link2, MessageSquare } from "lucide-react";
import { editorialMetadata } from "@/lib/site";
import {
  downloadStem,
  stack2Base as base,
  stack2Record,
  stack2Records,
  stack2Config,
  stack2Url,
} from "@/lib/stack2";

type Props = { params: Promise<{ slug: string }> };
function lookup(slug: string) {
  const config = stack2Config.get(slug.toLowerCase());
  if (config) permanentRedirect(stack2Url(config.record.id) + "#" + config.id);
  const r = stack2Record.get(slug);
  if (!r) notFound();
  return r;
}
export function generateStaticParams() {
  return stack2Records.map((r) => ({ slug: r.id.toLowerCase() }));
}
export async function generateMetadata({ params }: Props) {
  const r = lookup((await params).slug);
  return editorialMetadata(
    stack2Url(r.id),
    r.title + " · " + r.id,
    r.summary,
  );
}
export default async function Document({ params }: Props) {
  const r = lookup((await params).slug);
  const stem = downloadStem(r.id);
  const markdown = await readFile(
    path.join(process.cwd(), "public", stem + ".md"),
    "utf8",
  );
  const blocks = markdown.split(/^## \d+\. [^\r\n]+\r?$/m).slice(1);
  const comment = base + "/comment?record=" + r.id;
  return (
    <>
      <div className="sp-crumb">
        <Link href="/specs">Specifications</Link>
        <span>/</span>
        <Link href="/specs#library">Library</Link>
        <span>/</span>
        {r.id}
      </div>
      <div className="sp-reader-head">
        <p className="sp-label">{r.id} · {r.family} · Rev NC · Draft</p>
        <h1>{r.title}</h1>
        <p className="sp-lead">{r.summary}</p>
        <div className="sp-actions">
          <Link className="sp-action" href={comment}>
            <MessageSquare size={16} />
            Comment on this document
          </Link>
          <a download href={stem + ".md"}>
            <Download size={16} />
            Markdown
          </a>
          <a download href={stem + ".json"}>
            <Download size={16} />
            JSON
          </a>
        </div>
      </div>
      {r.source.endsWith("catalog-v1.json")&&<aside><SourcePedigreePill refIds={edition.references.filter(ref=>ref.applied_in.includes(r.id)).map(ref=>ref.ref_id)}/>{edition.myths.filter(m=>m.linked_spec_ids.includes(r.id)).map(m=><MythCalloutBadge key={m.myth_id} mythId={m.myth_id}/>)}</aside>}
      <p className="sp-note">
        This AI-drafted candidate awaits curator review. Citations and limits
        need verification before operational use.
      </p>
      <div className="sp-reader sp-two-reader">
        <ReaderNav sections={r.sections} />
        <article>
          {r.sections.map((s, i) => (
            <section key={s.id} id={s.id} className="sp-two-section">
              <h2>
                <a href={"#" + s.id}>
                  {i + 1}. {s.title}
                  <Link2 size={16} aria-hidden="true" />
                </a>
              </h2>
              <div className="sp-prose">
                <Markdown
                  skipHtml
                  remarkPlugins={[remarkGfm]}
                  components={{
                    table: ({ children }) => (
                      <div
                        className="sp-table-scroll"
                        tabIndex={0}
                        role="region"
                        aria-label={s.title + " table"}
                      >
                        <table>{children}</table>
                      </div>
                    ),
                    td: ({ children }) =>
                      typeof children === "string" &&
                      r.configs.includes(children) ? (
                        <td id={children}>
                          <strong>{children}</strong>
                          <Link
                            className="config-feedback"
                            href={comment + "&clause=" + children}
                          >
                            Comment on {children}
                          </Link>
                        </td>
                      ) : (
                        <td
                          id={
                            s.title === "Process controls" &&
                            typeof children === "string" &&
                            /^R[1-9]\d*$/.test(children)
                              ? children
                              : undefined
                          }
                        >
                          {children}
                        </td>
                      ),
                  }}
                >
                  {blocks[i]}
                </Markdown>
              </div>
              <Link
                className="sp-comment-link"
                href={comment + "&clause=" + s.id}
              >
                Comment on section {i + 1} →
              </Link>
            </section>
          ))}
          <section className="sp-section" id="provenance">
            <h2>Source and related documents</h2>
            <dl className="sp-fields">
              <div>
                <dt>Canonical identifier</dt>
                <dd>
                  <code>{r.uri}</code>
                </dd>
              </div>
              <div>
                <dt>Source in the candidate package</dt>
                <dd>{r.source}</dd>
              </div>
              <div>
                <dt>Source SHA-256</dt>
                <dd>
                  <code>{r.sourceHash}</code>
                </dd>
              </div>
              <div>
                <dt>Document text SHA-256</dt>
                <dd>
                  <code>{r.textHash}</code>
                </dd>
              </div>
            </dl>
            {r.refs.length > 0 && (
              <ul className="sp-related">
                {r.refs.map((id) => (
                  <li key={id}>
                    <Link href={stack2Url(id)}>
                      <span>{id} · Rev NC</span>
                      {stack2Record.get(id.toLowerCase())?.title}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
          <nav className="sp-document-pager" aria-label="Adjacent specifications">
            {stack2Records[stack2Records.indexOf(r) - 1] && <Link href={stack2Url(stack2Records[stack2Records.indexOf(r) - 1].id)}><small>← Previous specification</small><strong>{stack2Records[stack2Records.indexOf(r) - 1].id}</strong><span>{stack2Records[stack2Records.indexOf(r) - 1].title}</span></Link>}
            {stack2Records[stack2Records.indexOf(r) + 1] && <Link href={stack2Url(stack2Records[stack2Records.indexOf(r) + 1].id)}><small>Next specification →</small><strong>{stack2Records[stack2Records.indexOf(r) + 1].id}</strong><span>{stack2Records[stack2Records.indexOf(r) + 1].title}</span></Link>}
          </nav>
        </article>
      </div>
    </>
  );
}

