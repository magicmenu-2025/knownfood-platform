// Render editorial metadata with the deployment runtime SITE_URL.
export const dynamic = "force-dynamic";
import type { Metadata } from "next";
import { FoundationHome } from "@/components/foundation-home";
export const metadata: Metadata = { alternates: { canonical: "/" } };
export default function Home() {
  return <FoundationHome />;
}
