export const SITE_NAME = "Knowing Food Foundation";
// SITE_URL is the existing server runtime setting supplied by the KnownFood deployment.
export const SITE_ORIGIN = new URL(process.env.SITE_URL || process.env.NEXT_PUBLIC_SITE_URL || "https://knownfood.org").origin;
export const SITE_DESCRIPTION = "Food knowledge, for the common good. A shared foundation for food data, recipes and culinary knowledge.";
