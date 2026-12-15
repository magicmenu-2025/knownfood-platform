import {DietPanel} from "@/components/plating/site-panels";
import { DietDirectory } from "@/components/diets";
import { PublicPage } from "@/lib/public-pages";
export const metadata = { title: "Diet protocol commons", alternates: { canonical: "/diets" } };
export default function Page() {
  return (
    <PublicPage paths={["diets"]}>
      <><DietDirectory /><DietPanel/></>
    </PublicPage>
  );
}
