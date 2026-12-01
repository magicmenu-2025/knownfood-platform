import type { Metadata } from "next";
import Link from "next/link";
import { Sprout, CodeXml } from "lucide-react";
import "@fontsource/dm-sans/400.css";
import "@fontsource/dm-sans/600.css";
import "@fontsource/instrument-serif/400.css";
import "@fontsource/instrument-serif/400-italic.css";
import "./style.css";
export const metadata: Metadata = {
  metadataBase: new URL(process.env.SITE_URL || "http://localhost:3000"),
  title: {
    default: "KnownFood.org · Public food index",
    template: "%s · KnownFood.org",
  },
  description:
    "Explore public product data, ingredients, allergen declarations and source evidence.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header>
          <nav className="wrap">
            <Link href="/" className="wordmark">
              <Sprout size={30} />
              KnownFood<span>.org</span>
            </Link>
            <div className="navlinks">
              <Link href="/search">Food index</Link>
              <Link href="/search?view=recalls">Recall alerts</Link>
              <Link className="devlink" href="/developers">
                <CodeXml size={17} /> Developers
              </Link>
            </div>
          </nav>
        </header>
        {children}
        <footer>
          <div className="wrap">
            <Link href="/" className="wordmark">
              <Sprout />
              KnownFood.org
            </Link>
            <span>Public food data for everyone.</span>
            <Link href="/developers">API documentation ↗</Link>
          </div>
        </footer>
      </body>
    </html>
  );
}
