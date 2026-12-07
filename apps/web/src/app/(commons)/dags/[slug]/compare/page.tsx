import { Reviews } from "@/components/reviews";
import { editorialMetadata } from "@/lib/site";

type Props = { params: Promise<{ slug: string }> };
export const revalidate = 60;
export function generateStaticParams() { return []; }

export async function generateMetadata({ params }: Props) {
  const path = "/dags/" + encodeURIComponent((await params).slug) + "/compare";
  return editorialMetadata(path, "Compare recipe revisions", "Inspect changes to ingredients, nutrition and allergens.");
}

export default async function Compare({ params }: Props) {
  return <Reviews slug={(await params).slug} queue={false} />;
}
