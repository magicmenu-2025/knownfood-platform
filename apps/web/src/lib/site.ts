import type { Metadata } from "next";

export const SITE_NAME = "Knowing Food Foundation";
// SITE_URL is the existing server runtime setting supplied by the KnownFood deployment.
export const SITE_ORIGIN = new URL(process.env.SITE_URL || process.env.NEXT_PUBLIC_SITE_URL || "https://knowingfood.org").origin;
export const SITE_DESCRIPTION = "Look up food ingredients, nutrition and allergen evidence, explore recipes as flow diagrams, and learn how kitchens prepare and verify meals.";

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
