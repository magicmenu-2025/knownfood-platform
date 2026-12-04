import type { Metadata } from "next";
import "@fontsource-variable/archivo/standard.css";
import "@fontsource-variable/newsreader/opsz.css";
import "@fontsource/ibm-plex-mono/latin-400.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "@fontsource/ibm-plex-mono/latin-600.css";
import "@xyflow/react/dist/style.css";
import "@xyflow/react/xy-theme.css";
import "./globals.css";
import "./knownfood.css";
import "./knowing.css";
import { SITE_NAME, SITE_ORIGIN, SITE_DESCRIPTION } from "@/lib/site";
export const metadata: Metadata = {
  robots: new URL(SITE_ORIGIN).hostname.startsWith("staging.") ? { index: false, follow: false } : undefined,
  metadataBase: new URL(SITE_ORIGIN),
  title: {
    default: `${SITE_NAME} — Food, recipes and kitchen practices`,
    template: `%s · ${SITE_NAME}`,
  },
  description: SITE_DESCRIPTION,
  openGraph: { title: SITE_NAME, description: SITE_DESCRIPTION, siteName: SITE_NAME, locale: "en_US", type: "website", images: [{ url: "/tomatoes.jpg", alt: `${SITE_NAME} — food knowledge for the common good` }] },
  twitter: { card: "summary_large_image", title: SITE_NAME, description: SITE_DESCRIPTION, images: ["/tomatoes.jpg"] },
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
