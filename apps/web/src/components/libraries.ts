import { SITE_NAME } from "@/lib/site";

export const LIBRARIES = [
  {
    id: "food" as const,
    cls: "d-food",
    name: SITE_NAME,
    question: "Food products and ingredients",
    holds: "Ingredients, products, suppliers, nutrition and allergens",
    short: "What exists",
  },
  {
    id: "recipes" as const,
    cls: "d-recipes",
    name: "Knowing Recipes",
    question: "How can food be combined into meals?",
    holds: "Validated recipes, quantities, methods and yields",
    short: "What can be made",
  },
  {
    id: "kitchens" as const,
    cls: "d-kitchens",
    name: "Knowing Kitchens",
    question: "How do culinary processes work in practice?",
    holds: "Techniques, equipment, processes and measured evidence",
    short: "How it is made",
  },
  {
    id: "physics" as const,
    cls: "d-physics",
    name: "Knowing Physics",
    question: "How will this recipe behave in the kitchen?",
    holds: "Culinary operations, heat transfer, flavor and recipe audits",
    short: "How a recipe behaves",
  },
]

