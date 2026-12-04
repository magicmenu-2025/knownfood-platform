import Link from "next/link";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import { notFound } from "next/navigation";
import { editorialMetadata } from "@/lib/site";
import {
  stack3,
  stack3Base,
  stack3Edition,
  packagesById,
  referencesById,
  sectionsById,
  sectionAnchor,
  sectionUrl,
  itemUrl,
  commentUrl,
  publishers,
} from "@/lib/stack3";
type Props = { params: Promise<{ edition: string; slug: string }> };
function resolve(edition: string, slug: string) {
  if (edition !== stack3Edition || slug !== slug.toLowerCase()) notFound();
  const id = slug.toUpperCase();
  const pkg = packagesById.get(id),
    ref = referencesById.get(id);
  if (!pkg && !ref) notFound();
  return { id, pkg, ref, title: pkg?.title || ref?.title || id };
}
export function generateStaticParams() {
  return [...stack3.packages, ...stack3.references].map((r) => ({
    edition: stack3Edition,
    slug: r.id.toLowerCase(),
  }));
}
export async function generateMetadata({ params }: Props) {
  const { edition, slug } = await params;
  const r = resolve(edition, slug);
  return editorialMetadata(
    itemUrl(r.id),
    r.title + " · " + r.id + " · Stack 3",
    "Public consultation on " +
      r.id +
      " in the Stack 3 engineering compendium.",
  );
}
export default async function Reader({ params }: Props) {
  const { edition, slug } = await params;
  const { id, pkg, ref, title } = resolve(edition, slug);
  return (
    <>
      <div className="sp-crumb">
        <Link href="/specs">Specifications</Link>
        <span>/</span>
        <Link href={stack3Base}>Stack 3</Link>
        <span>/</span>
        {id}
      </div>
      <div className="sp-reader-head">
        <p className="sp-label">
          Stack 3 · {ref?.kind || "Public review candidate"} · {id}
        </p>
        <h1>{title}</h1>
        <div className="sp-actions">
          <Link href={commentUrl(id)} className="sp-action">
            Comment on {id}
          </Link>
          <a download href={itemUrl(id) + "/download"}>
            Download JSON
          </a>
          <Link href={stack3Base + "#library"}>Back to library</Link>
        </div>
      </div>
      {pkg && (
        <>
          <p className="sp-note">{pkg.notice}</p>
          <div className="sp-reader sp-two-reader">
            <aside>
              <strong>In this work package</strong>
              {pkg.sections.map((s) => (
                <a key={s.id} href={"#" + sectionAnchor(s.id)}>
                  {s.id} · {s.title}
                </a>
              ))}
            </aside>
            <article>
              {pkg.sections.map((s) => (
                <section
                  key={s.id}
                  className="sp-two-section"
                  id={sectionAnchor(s.id)}
                >
                  <h2>
                    {s.id === "matrix"
                      ? "Dependency matrix"
                      : s.id + " " + s.title}
                  </h2>
                  <div className="sp-note">
                    <small>
                      Stack 3 · {edition} · source lines {s.start}–{s.end}.{" "}
                      {pkg.notice}
                    </small>
                  </div>
                  <div className="sp-prose sp-three-prose">
                    <Markdown
                      skipHtml
                      remarkPlugins={[remarkGfm, remarkMath]}
                      rehypePlugins={[
                        [
                          rehypeKatex,
                          {
                            output: "mathml",
                            trust: false,
                            strict: "ignore",
                            throwOnError: false,
                          },
                        ],
                      ]}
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
                        code: ({ children, className }) => {
                          const key =
                            typeof children === "string"
                              ? children.split(" ")[0]
                              : "";
                          return !className && referencesById.has(key) ? (
                            <Link href={itemUrl(key)}>
                              <code>{children}</code>
                            </Link>
                          ) : (
                            <code className={className}>{children}</code>
                          );
                        },
                      }}
                    >
                      {s.markdown}
                    </Markdown>
                  </div>

                  <div className="sp-actions">
                    <Link href={commentUrl(id, s.id)}>
                      Comment on {s.id === "matrix" ? "the matrix" : "§" + s.id}{" "}
                      →
                    </Link>
                  </div>
                </section>
              ))}
            </article>
          </div>
        </>
      )}
      {ref && (
        <>
          <p className="sp-note">
            {ref.kind === "Numbering example"
              ? "This identifier illustrates a numbering allocation in Stack 3."
              : "This identifier appears in the Stack 3 proposal."}{" "}
            It carries no product approval or qualification.
          </p>
          {ref.stack1Title && (
            <div className="sp-section">
              <h2>Same ID in Stack 1</h2>
              <p>
                Stack 1 uses {id} for{" "}
                <Link className="sp-inline-link" href={"/specs/stack1/" + slug}>
                  {ref.stack1Title}
                </Link>
                . Each edition has its own scope and review history.
              </p>
            </div>
          )}
          <section className="sp-section">
            <h2>Where it appears</h2>
            <ul className="sp-related">
              {ref.locations.map((l) => (
                <li key={l.package + l.section}>
                  <Link href={sectionUrl(l.package, l.section)}>
                    <span>
                      Stack 3 · {l.package} · §{l.section} · source line{" "}
                      {l.line}
                    </span>
                    {sectionsById.get(l.section)?.title}
                  </Link>
                  <Link
                    className="sp-comment-link"
                    href={commentUrl(id, l.section)}
                  >
                    Comment on {id} in §{l.section} →
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
      <section className="sp-section">
        <h2>Source and edition</h2>
        <p>
          Stack 3 · {edition} · {stack3.sourceFile}
        </p>
        <p className="sp-sourcehash">
          Source SHA-256 <code>{stack3.sourceSha256}</code>
        </p>
        {pkg &&
          publishers.some((p) =>
            pkg.sections.some((s) => p.pattern.test(s.markdown)),
          ) && (
            <>
              <h3>Publisher references</h3>
              <p>
                Use these references to check the compendium’s citations and
                their applicability.
              </p>
              <ul className="sp-related">
                {publishers
                  .filter((p) =>
                    pkg.sections.some((s) => p.pattern.test(s.markdown)),
                  )
                  .map((p) => (
                    <li key={p.url}>
                      <a href={p.url}>{p.title} ↗</a>
                    </li>
                  ))}
              </ul>
            </>
          )}
      </section>
    </>
  );
}
