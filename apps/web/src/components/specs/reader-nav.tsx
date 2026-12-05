"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, ChevronDown } from "lucide-react";
export function ReaderNav({ sections }: { sections: { id: string; title: string }[] }) {
  const [active, setActive] = useState(sections[0]?.id || "");
  useEffect(() => {
    const ids = [...sections.map((section) => section.id), "provenance"];
    let frame = 0;
    const update = () => {
      frame = 0;
      let current = ids[0];
      for (const id of ids) {
        const element = document.getElementById(id);
        if (element) {
          const offset = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) + parseFloat(getComputedStyle(element).scrollMarginTop);
          if (element.getBoundingClientRect().top <= Math.max(100, offset + 8)) current = id;
        }
      }
      setActive(current);
    };
    const schedule = () => { if (!frame) frame = requestAnimationFrame(update); };
    schedule();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    return () => { cancelAnimationFrame(frame); window.removeEventListener("scroll", schedule); window.removeEventListener("resize", schedule); };
  }, [sections]);
  const links = <nav aria-label="In this document">{sections.map((section, index) => <a key={section.id} href={"#" + section.id} aria-current={active === section.id ? "location" : undefined} onClick={() => setActive(section.id)}><span>{String(index + 1).padStart(2, "0")}</span>{section.title}</a>)}<a href="#provenance" aria-current={active === "provenance" ? "location" : undefined}>Source & related documents</a></nav>;
  return <aside className="sp-reader-navigation"><Link className="sp-reader-back" href="/specs#library"><ArrowLeft size={15} /> Specification library</Link><div className="sp-desktop-toc"><strong>In this document</strong>{links}</div><details className="sp-mobile-toc"><summary>In this document <ChevronDown size={16} /></summary>{links}</details></aside>;
}
