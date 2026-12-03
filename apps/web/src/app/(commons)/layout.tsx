import { Shell } from "@/components/shell";
import { workspaceDemo } from "@/lib/public-pages";
export const dynamic = "force-dynamic";
export default async function CommonsLayout({ children }: { children: React.ReactNode }) {
  return <Shell demo={await workspaceDemo()}>{children}</Shell>;
}
