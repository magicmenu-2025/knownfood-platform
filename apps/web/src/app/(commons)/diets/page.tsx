import { DietDirectory } from "@/components/diets";
import { PublicPage } from "@/lib/public-pages";
export const metadata = { title: "Diet protocol commons" };
export default function Page() {
  return (
    <PublicPage paths={["diets"]}>
      <DietDirectory />
    </PublicPage>
  );
}
