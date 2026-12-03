import type { Metadata } from "next";
import "@fontsource-variable/dm-sans/wght.css";
import "@fontsource/instrument-serif/latin-400.css";
import "@fontsource/instrument-serif/latin-400-italic.css";
import "@xyflow/react/dist/style.css";
import "@xyflow/react/xy-theme.css";
import "./globals.css";
import { Shell } from "@/components/shell";
import { workspaceDemo } from "@/lib/public-pages";
export const metadata: Metadata = {
  title: {
    default: "LibreKitchen — Recipe Commons",
    template: "%s · LibreKitchen",
  },
  description:
    "Explore open recipe graphs, diet protocols and verified kitchen operations.",
};
export const dynamic = "force-dynamic";
export default async function Layout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <a className="skip" href="#content">
          Skip to content
        </a>
        <Shell demo={await workspaceDemo()}>{children}</Shell>
      </body>
    </html>
  );
}
