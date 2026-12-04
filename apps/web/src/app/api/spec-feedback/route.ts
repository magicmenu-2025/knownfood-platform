import { stack2Edition, validStack2Scope } from "@/lib/stack2";
import { createHash } from "node:crypto";
import {
  S3Client,
  PutObjectCommand,
  S3ServiceException,
} from "@aws-sdk/client-s3";
import { bySlug, edition } from "@/lib/specs";

import { stack3Edition, validStack3Scope } from "@/lib/stack3";

function validScope(stack: 1 | 2 | 3, record: unknown, clause: unknown) {
  if (stack === 3) return validStack3Scope(record, clause);
  if (stack === 2) return validStack2Scope(record, clause);
  const target =
    typeof record === "string" ? bySlug.get(record.toLowerCase()) : undefined;
  return (
    (record === null || (target?.id === record && !!target)) &&
    (clause === null || target?.clauses.some((c) => c.id === clause))
  );
}

const s3 = new S3Client({});
const limit = 24576;
function result(status: number, data: object = {}) {
  return Response.json(data, {
    status,
    headers: { "Cache-Control": "no-store" },
  });
}
export async function POST(request: Request) {
  if (request.headers.get("content-type")?.split(";")[0] !== "application/json")
    return result(415);
  if (Number(request.headers.get("content-length")) > limit) return result(413);
  const reader = request.body?.getReader();
  if (!reader) return result(400);
  const chunks: Uint8Array[] = [];
  let size = 0;
  let input;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.length;
      if (size > limit) {
        await reader.cancel();
        return result(413);
      }
      chunks.push(value);
    }
    input = JSON.parse(Buffer.concat(chunks).toString("utf8"));
  } catch {
    return result(400);
  }
  if (!input || typeof input !== "object") return result(400);
  const stack = input.stack === undefined ? 1 : input.stack;
  if (stack !== 1 && stack !== 2 && stack !== 3) return result(400);
  const revision = { 1: edition, 2: stack2Edition, 3: stack3Edition }[
    stack as 1 | 2 | 3
  ];
  if (input.edition !== revision) return result(400);
  const { record, clause, token, comment } = input;
  if (
    !validScope(stack, record, clause) ||
    typeof token !== "string" ||
    !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(
      token,
    ) ||
    typeof comment !== "string" ||
    !comment.trim() ||
    comment.length > 4000
  )
    return result(400);
  const bucket = process.env.SPEC_FEEDBACK_BUCKET;
  if (!bucket) return result(503);
  const feedback = {
    stack,
    edition: revision,
    record,
    clause,
    comment: comment.trim(),
  };
  const receipt = createHash("sha256")
    .update(token + JSON.stringify(feedback))
    .digest("hex")
    .slice(0, 32);
  try {
    await s3.send(
      new PutObjectCommand({
        Bucket: bucket,
        Key: "private/spec-feedback/stack" + stack + "/" + receipt + ".json",
        Body: JSON.stringify({
          ...feedback,
          receipt,
          received_at: new Date().toISOString(),
        }),
        ContentType: "application/json",
        IfNoneMatch: "*",
      }),
    );
  } catch (error) {
    // An identical retry after a lost response has already reached the review inbox.
    if (!(
      error instanceof S3ServiceException &&
      error.$metadata.httpStatusCode === 412
    ))
      return result(503);
  }
  return result(201, { receipt });
}
