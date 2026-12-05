"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, ChevronDown } from "lucide-react";
export function ReaderNav({ sections }: { sections: { id: string; title: string }[] }) {
  const [active, setActive] = useState(sections[0]?.id || "");
  useEffect(() => {
    const observer = new IntersectionObserver((entries) => {
      const visible = entries.filter((entry) => entry.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
      if (visible[0]) setActive(visible[0].target.id);
    }, { rootMargin: "-90px 0px -60% 0px" });
    for (const section of [...sections, { id: "provenance" }]) {
      const element = document.getElementById(section.id);
      if (element) observer.observe(element);
    }
    return () => observer.disconnect();
  }, [sections]);
  const links = <nav aria-label="In this document">{sections.map((section, index) => <a key={section.id} href={"#" + section.id} aria-current={active === section.id ? "location" : undefined} onClick={() => setActive(section.id)}><span>{String(index + 1).padStart(2, "0")}</span>{section.title}</a>)}<a href="#provenance" aria-current={active === "provenance" ? "location" : undefined}>Source & related documents</a></nav>;
  return <aside className="sp-reader-navigation"><Link className="sp-reader-back" href="/specs#library"><ArrowLeft size={15} /> Specification library</Link><div className="sp-desktop-toc"><strong>In this document</strong>{links}</div><details className="sp-mobile-toc"><summary>In this document <ChevronDown size={16} /></summary>{links}</details></aside>;
}
