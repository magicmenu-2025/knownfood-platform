// Render editorial metadata with the deployment runtime SITE_URL.
export const dynamic = "force-dynamic";
import { SITE_NAME, SITE_ORIGIN, SITE_DESCRIPTION, editorialMetadata } from "@/lib/site";
import { FoundationHome } from "@/components/foundation-home";
export const metadata = editorialMetadata("/", "Food, recipes and kitchen practices", SITE_DESCRIPTION);
export default function Home() {
  const website = {
    "@context": "https://schema.org",
    "@type": "WebSite",
    name: SITE_NAME,
    url: SITE_ORIGIN + "/",
    description: SITE_DESCRIPTION,
  };
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(website).replace(/</g, "\\u003c") }} />
      <FoundationHome />
    </>
  );
}
