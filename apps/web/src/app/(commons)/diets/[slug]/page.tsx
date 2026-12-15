import handbook from "../../../../../public/specifications/stack2/specs/KHB/KHB-0005.json";
import { DietWorkbench } from "@/components/diet-workbench";
import { DietDirectory } from "@/components/diets";
import { PublicPage, articleMetadata } from "@/lib/public-pages";
type Params = Promise<{ slug: string }>;
export async function generateMetadata({ params }: { params: Params }) {
  const {slug}=await params;
  return handbook.data.protocols.some(p=>p.slug===slug)?{title:slug.replaceAll("-"," ")}:articleMetadata("diets",slug);
}
export default async function Page({ params }: { params: Params }) {
  const { slug } = await params;
  if(handbook.data.protocols.some(p=>p.slug===slug))return <DietWorkbench slug={slug}/>;
  return (
    <PublicPage paths={["diets?edition=v1", "diets/" + encodeURIComponent(slug)+"?edition=v1"]}>
      <DietDirectory slug={slug} />
    </PublicPage>
  );
}
