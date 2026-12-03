import type { Metadata } from "next";
import "@fontsource-variable/dm-sans/wght.css";
import "@fontsource/instrument-serif/latin-400.css";
import "@fontsource/instrument-serif/latin-400-italic.css";
import "@xyflow/react/dist/style.css";
import "@xyflow/react/xy-theme.css";
import "./globals.css";
import "./foundation.css";
import "./knownfood.css";
import { SITE_ORIGIN, SITE_DESCRIPTION } from "@/lib/site";
export const metadata: Metadata = {
  metadataBase: new URL(SITE_ORIGIN),
  title: {
    default: "Knowing Food — Food knowledge, for the common good",
    template: "%s · Knowing Food",
  },
  description: SITE_DESCRIPTION,
  openGraph: { title: "Knowing Food", description: SITE_DESCRIPTION, siteName: "Knowing Food", locale: "en_US", type: "website", images: [{ url: "/tomatoes.jpg", alt: "Knowing Food — food knowledge for the common good" }] },
  twitter: { card: "summary_large_image", title: "Knowing Food", description: SITE_DESCRIPTION, images: ["/tomatoes.jpg"] },
};
export default function Layout({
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
        {children}
      </body>
    </html>
  );
}
