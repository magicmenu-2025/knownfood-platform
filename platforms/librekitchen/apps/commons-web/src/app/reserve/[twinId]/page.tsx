import { Reserve } from "@/components/reserve";
import { partner } from "@/lib/server";
export default async function Page({
  params,
}: {
  params: Promise<{ twinId: string }>;
}) {
  const { twinId } = await params,
    p = partner(twinId);
  return <Reserve twinId={twinId} menu={p?.menu} partnerName={p?.name} />;
}
