import { Catalog } from "@/components/catalog";
import { PublicPage } from "@/lib/public-pages";
export default function Home() {
  return (
    <PublicPage catalog paths={["diets"]}>
      <Catalog />
    </PublicPage>
  );
}
