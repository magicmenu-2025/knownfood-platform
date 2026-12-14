import { readFile } from "node:fs/promises";
import path from "node:path";
import Link from "next/link";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";
import { editorialMetadata } from "@/lib/site";

export const metadata = editorialMetadata("/specs/monograph", "Culinary physics monograph", "Thermodynamics, flavor engineering and recipe graph operations in the Stack 2 reference monograph.");

export default async function Monograph() {
  const body = await readFile(path.join(process.cwd(), "public/specifications/stack2/monograph.md"), "utf8");
  return <article className="sp-prose">
    <nav className="sp-crumb"><Link href="/specs">Specifications</Link> / Monograph</nav>
    <p className="sp-note">Source monograph · Draft for review. Cooking targets in the worked examples depend on the applicable food code and validated process. Predicted carryover cannot establish a measured hold.</p>
    <div className="sp-actions"><Link href="/physics">Open physics workbench</Link><a download href="/specifications/stack2/monograph.md">Download Markdown</a></div>
    <p>For service, follow the governing lethality specification and measured cold-point requirements. The source text includes chef pull-temperature estimates. Federal consumer guidance specifies 145°F for finfish and 165°F for poultry. <a href="https://www.foodsafety.gov/food-safety-charts/safe-minimum-internal-temperatures">Federal temperature chart</a></p>
    <Markdown skipHtml remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}
      components={{table: ({ children }) => <div className="sp-table-scroll"><table>{children}</table></div>}}>
      {body}
    </Markdown>
  </article>;
}
