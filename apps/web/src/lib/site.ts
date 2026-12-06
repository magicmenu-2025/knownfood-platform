import type { Metadata } from "next";

export const SITE_NAME = "Knowing Food";
// SITE_URL is the existing server runtime setting supplied by the KnownFood deployment.
export const SITE_ORIGIN = new URL(process.env.SITE_URL || process.env.NEXT_PUBLIC_SITE_URL || "https://knowingfood.org").origin;
export const SITE_TAGLINE = "A MagicMenu Company";
export const OWNER_NAME = "MagicMenu, Inc.";
export const OWNER_URL = "https://magicmenu.ai";
export const OWNERSHIP_LINE = `${SITE_NAME} is wholly owned by ${OWNER_NAME}`;
export const STATUS_LINE = `${SITE_NAME} is a commercial business, wholly owned by ${OWNER_NAME} It is not a nonprofit.`;
export const STATUS_CHANGED_ON = "2026-12-05";
export const CONTACT_EMAIL: string = "";
export const contactHref = (subject: string, email = CONTACT_EMAIL) =>
  email ? `mailto:${email}?subject=${encodeURIComponent(subject)}` : "/contribute";
export const SITE_DESCRIPTION = "A food data API that links retail and foodservice products to allergen evidence, nutrition, pack sizes, recalls and modeled prices, with the source of each record.";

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
