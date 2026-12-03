import { DietDirectory } from "@/components/diets";
import { PublicPage, articleMetadata } from "@/lib/public-pages";
type Params = Promise<{ slug: string }>;
export async function generateMetadata({ params }: { params: Params }) {
  return articleMetadata("diets", (await params).slug);
}
export default async function Page({ params }: { params: Params }) {
  const { slug } = await params;
  return (
    <PublicPage paths={["diets", "diets/" + encodeURIComponent(slug)]}>
      <DietDirectory slug={slug} />
    </PublicPage>
  );
}
