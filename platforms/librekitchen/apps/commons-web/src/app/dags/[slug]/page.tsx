import { Article } from "@/components/article";
import { PublicPage, articleMetadata } from "@/lib/public-pages";
type Params = Promise<{ slug: string }>;
export async function generateMetadata({ params }: { params: Params }) {
  return articleMetadata("dags", (await params).slug);
}
export default async function Page({
  params,
  searchParams,
}: {
  params: Params;
  searchParams: Promise<{ action?: string; run_id?: string }>;
}) {
  const { slug } = await params,
    q = await searchParams;
  return (
    <PublicPage
      paths={[
        "dags/" +
          encodeURIComponent(slug) +
          "?servings=4&expand_subrecipes=false",
      ]}
    >
      <Article slug={slug} action={q.action} runId={q.run_id} />
    </PublicPage>
  );
}
