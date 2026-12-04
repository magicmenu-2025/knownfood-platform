import { notFound, permanentRedirect } from "next/navigation";
import {
  stack3Edition,
  stack3Base,
  itemUrl,
  packagesById,
  referencesById,
} from "@/lib/stack3";
export default async function Edition({
  params,
}: {
  params: Promise<{ edition: string }>;
}) {
  const { edition } = await params;
  if (edition === stack3Edition) permanentRedirect(stack3Base);
  const id = edition.toUpperCase();
  if (packagesById.has(id) || referencesById.has(id))
    permanentRedirect(itemUrl(id));
  notFound();
}
