// Render editorial metadata with the deployment runtime SITE_URL.
export const dynamic = "force-dynamic";
import { OWNER_NAME, OWNER_URL, SITE_NAME, SITE_ORIGIN, SITE_DESCRIPTION, editorialMetadata } from "@/lib/site";
import { FoundationHome } from "@/components/foundation-home";
export const metadata = editorialMetadata("/", "The connected food intelligence API", SITE_DESCRIPTION);
export default function Home() {
  const website = {
    "@context": "https://schema.org",
    "@type": "WebSite",
    "@id": SITE_ORIGIN + "/#website", name: SITE_NAME,
    url: SITE_ORIGIN + "/",
    description: SITE_DESCRIPTION,
  };
  const organization = {
    "@context": "https://schema.org", "@type": "Organization", "@id": SITE_ORIGIN + "/#organization", name: SITE_NAME, url: SITE_ORIGIN,
    parentOrganization: { "@type": "Organization", name: OWNER_NAME, url: OWNER_URL },
  };
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify([website, organization]).replace(/</g, "\\u003c") }} />
      <FoundationHome />
    </>
  );
}
