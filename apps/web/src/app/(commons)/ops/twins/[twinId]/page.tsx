export const dynamic = "force-dynamic";
import { Kitchen } from "@/components/ops";
export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ twinId: string }>;
  searchParams: Promise<{ run_id?: string }>;
}) {
  return (
    <Kitchen
      twinId={(await params).twinId}
      initialRun={(await searchParams).run_id}
    />
  );
}
