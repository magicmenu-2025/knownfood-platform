import { Reviews } from "@/components/reviews";
export default async function Page({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  return <Reviews slug={(await params).slug} queue={false} />;
}
