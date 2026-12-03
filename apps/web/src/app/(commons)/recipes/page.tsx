import type { Metadata } from "next";
import { Catalog } from "@/components/catalog";
import { PublicPage } from "@/lib/public-pages";
export const metadata: Metadata = {
  title: "Knowing Recipes — The LibreKitchen commons",
  description: "Explore versioned recipes, ingredients and preparation graphs in the LibreKitchen recipe commons, part of KnownFood.org.",
  alternates: { canonical: "/recipes" },
};
export default function RecipesPage() {
  return <PublicPage catalog paths={["diets"]}><Catalog /></PublicPage>;
}
