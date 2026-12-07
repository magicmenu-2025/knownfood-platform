export const dynamic = "force-dynamic";
import { Reserve } from "@/components/reserve";
import { partner, ReservationPartnersError } from "@/lib/server";
export default async function Page({
  params,
}: {
  params: Promise<{ twinId: string }>;
}) {
  const { twinId } = await params;
  let p: Awaited<ReturnType<typeof partner>>;
  try {
    p = await partner(twinId);
  } catch (error) {
    if (!(error instanceof ReservationPartnersError)) throw error;
    return (
      <div className="wrap">
        <h1>Guest reservations are temporarily unavailable.</h1>
        <p role="alert">Please try again later or contact the restaurant.</p>
      </div>
    );
  }
  // Only the public menu/name cross the Server Component boundary.
  return <Reserve twinId={twinId} menu={p?.menu} partnerName={p?.name} />;
}
