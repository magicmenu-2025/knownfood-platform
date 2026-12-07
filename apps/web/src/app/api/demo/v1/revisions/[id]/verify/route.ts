import { createHash, createPublicKey, verify } from "node:crypto";
import seed from "@kitchen-demo/seed.json";
import { canonical, recipeContent } from "@/lib/revision";
import type { Dag } from "@/types/api";
export async function GET(
  _: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params;
  const dag = seed.dags.find((d) => d.revision.id === id);
  if (!dag)
    return Response.json({ detail: "Unknown demo revision" }, { status: 404 });
  const r = dag.revision;
  const computed = createHash("sha256")
    .update(recipeContent(dag as unknown as Dag))
    .digest("hex");
  const validHash = computed === r.content_hash_sha256;
  const signed = r.trust_tier === 3;
  const key = createPublicKey({
    key: {
      kty: "OKP",
      crv: "Ed25519",
      x: Buffer.from(seed.signature.key, "base64").toString("base64url"),
    },
    format: "jwk",
  });
  const valid =
    signed &&
    verify(
      null,
      Buffer.from(computed + ":" + canonical(seed.signature.scope)),
      key,
      Buffer.from(seed.signature.signature, "base64"),
    );
  return Response.json({
    revision_id: id,
    valid: validHash && (!signed || valid),
    content_hash_valid: validHash,
    trust_tier: r.trust_tier,
    effective_trust_tier: validHash ? (signed && !valid ? 1 : r.trust_tier) : 0,
    valid_attestations: Number(valid),
    active_attestations: Number(signed),
  });
}
