export const dynamic = "force-dynamic";
import { PrepCard } from "@/components/reserve";
export default async function Page({
  params,
}: {
  params: Promise<{ twinId: string; id: string }>;
}) {
  return <PrepCard {...await params} />;
}
