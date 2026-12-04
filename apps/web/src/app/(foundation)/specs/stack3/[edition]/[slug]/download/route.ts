import { stack3Download, stack3Edition } from "@/lib/stack3";
export async function GET(
  _request: Request,
  { params }: { params: Promise<{ edition: string; slug: string }> },
) {
  const { edition, slug } = await params;
  const data =
    edition === stack3Edition && slug === slug.toLowerCase()
      ? stack3Download(slug.toUpperCase())
      : null;
  if (!data) return new Response(null, { status: 404 });
  return Response.json(data, {
    headers: {
      "Content-Disposition":
        'attachment; filename="stack3-' +
        edition +
        "-" +
        data.record +
        '.json"',
      "X-Content-Type-Options": "nosniff",
    },
  });
}
