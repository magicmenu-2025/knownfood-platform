import type { Metadata } from "next";

// Stable FHIR coding identity shared by staging and production orders.
export const DIET_PROTOCOL_CODE_SYSTEM = "https://knowing.food/fhir/CodeSystem/diet-protocol";
export const SITE_NAME = "Knowing.Food";
// SITE_URL remains a server fallback for existing deployments.
export const SITE_ORIGIN = new URL(process.env.NEXT_PUBLIC_SITE_URL || process.env.SITE_URL || "https://knowing.food").origin;
export const API_ORIGIN = new URL(process.env.NEXT_PUBLIC_API_URL || "https://api.knowing.food").origin;
export const MCP_URL = process.env.NEXT_PUBLIC_MCP_URL || API_ORIGIN + "/mcp";
export const STREAM_URL = process.env.NEXT_PUBLIC_STREAM_URL || "wss://stream.knowing.food";
export const SITE_TAGLINE = "A brand of MagicMenu, Inc.";
export const OWNER_NAME = "MagicMenu, Inc.";
export const OWNER_URL = "https://magicmenu.ai";
export const OWNERSHIP_LINE = `${SITE_NAME} is a brand of ${OWNER_NAME}`;
export const STATUS_LINE = `${SITE_NAME} is a commercial food-intelligence brand of ${OWNER_NAME} It is not a nonprofit. © 2026 MagicMenu, Inc.`;
export const CONTACT_EMAIL = process.env.NEXT_PUBLIC_CONTACT_EMAIL || "hello@knowing.food";
export const contactHref = (subject: string, email = CONTACT_EMAIL) =>
  email ? `mailto:${email}?subject=${encodeURIComponent(subject)}` : "/contribute";
export const SITE_DESCRIPTION = "Commercial food intelligence from Knowing.Food, a brand of MagicMenu, Inc. Connect retail and foodservice product evidence, computable recipes, clinical diets and kitchen execution.";

export function editorialMetadata(path: string, title: string, description: string): Metadata {
  return {
    title,
    description,
    alternates: { canonical: path },
    openGraph: {
      type: "website", siteName: SITE_NAME, title, description, url: path,
      images: [{ url: "/tomatoes.jpg", alt: "Fresh tomatoes" }],
    },
    twitter: { card: "summary_large_image", title, description, images: ["/tomatoes.jpg"] },
  };
}
