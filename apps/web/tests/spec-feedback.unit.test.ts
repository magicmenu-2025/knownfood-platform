import { randomUUID } from "node:crypto";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
const send = vi.hoisted(() => vi.fn());
vi.mock("@aws-sdk/client-s3", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@aws-sdk/client-s3")>()),
  S3Client: class {
    send = send;
  },
}));
import { S3ServiceException } from "@aws-sdk/client-s3";
import { POST } from "../src/app/api/spec-feedback/route";
import { definitions, citations, bySlug, edition } from "../src/lib/specs";
const payload = {
  token: randomUUID(),
  edition,
  record: "KHB",
  clause: "KHB.01",
  comment: "Clarify reviewer responsibilities.",
};
const submit = (body: object) =>
  POST(
    new Request("https://knowingfood.org/api/spec-feedback", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body),
    }),
  );
beforeEach(() => {
  vi.stubEnv("SPEC_FEEDBACK_BUCKET", "test-bucket");
  send.mockReset();
});
afterEach(() => vi.unstubAllEnvs());
it("resolves every reference in the published edition", () => {
  expect(definitions).toHaveLength(67);
  expect(definitions.flatMap((r) => r.clauses)).toHaveLength(357);
  for (const r of definitions) {
    expect(r.rev).toBe(edition);
    for (const pin of r.deps) {
      const [id, rev] = pin.split("@");
      expect(bySlug.get(id.toLowerCase())?.rev).toBe(rev);
    }
    for (const c of r.clauses)
      for (const id of c.sources) expect(citations.has(id)).toBe(true);
  }
});
it("acknowledges a saved, scoped comment and recognizes an identical retry", async () => {
  const res = await submit(payload);
  expect(res.status).toBe(201);
  const { receipt } = await res.json();
  expect(send.mock.calls[0][0].input).toMatchObject({
    Bucket: "test-bucket",
    Key: "private/spec-feedback/stack1/" + receipt + ".json",
    IfNoneMatch: "*",
  });
  expect(JSON.parse(send.mock.calls[0][0].input.Body)).toMatchObject({
    stack: 1,
    edition,
    clause: "KHB.01",
    record: "KHB",
    comment: payload.comment,
  });
  send.mockRejectedValueOnce(
    new S3ServiceException({
      name: "PreconditionFailed",
      $metadata: { httpStatusCode: 412 },
      $fault: "client",
      message: "Already stored",
    }),
  );
  expect(await (await submit(payload)).json()).toEqual({ receipt });
});
it.each([
  { edition: "other" },
  { record: "missing" },
  { clause: "KHB.999" },
  { comment: " " },
  { comment: "x".repeat(4001) },
  { token: 0 },
])("rejects invalid review input %o", async (change) => {
  expect((await submit({ ...payload, ...change })).status).toBe(400);
  expect(send).not.toHaveBeenCalled();
});
it("reports a delivery failure and accepts whole-stack feedback", async () => {
  send.mockRejectedValueOnce(new Error("unavailable"));
  expect(
    (await submit({ ...payload, record: null, clause: null })).status,
  ).toBe(503);
  expect(
    (await submit({ ...payload, record: null, clause: null })).status,
  ).toBe(201);
});

it("isolates Stack 2 feedback and validates document, configuration and numbered section scopes", async () => {
  const review = {
    ...payload,
    stack: 2,
    edition: "v0.1 · Rev NC",
    record: "KFS-3101",
    clause: "KFS-3101-0001",
  };
  const saved = await submit(review);
  expect(saved.status).toBe(201);
  const { receipt } = await saved.json();
  expect(send.mock.calls[0][0].input.Key).toBe(
    "private/spec-feedback/stack2/" + receipt + ".json",
  );
  for (const clause of [null, "section-1"])
    expect((await submit({ ...review, clause })).status).toBe(201);
  expect((await submit({ ...review, record: null, clause: null })).status).toBe(
    201,
  );
  for (const change of [
    { stack: 1 },
    { stack: 3 },
    { edition: payload.edition },
    { record: "KHB" },
    { clause: "KFS-1101-0001" },
    { clause: "section-999" },
  ]) {
    expect((await submit({ ...review, ...change })).status).toBe(400);
  }
});

it.each(["KFS-1200", "KFS-4200"])(
  "keeps identically numbered records and receipts edition-specific for %s",
  async (record) => {
    const { stack3Edition, stack3Download } = await import("../src/lib/stack3");
    const first = bySlug.get(record.toLowerCase())!;
    const third = stack3Download(record);
    expect(third).toMatchObject({
      stack: 3,
      edition: stack3Edition,
      record,
      classification: "Numbering example",
      citations: expect.arrayContaining([
        expect.objectContaining({
          section: "1.2",
          url: expect.stringContaining(
            "/stack3/" + stack3Edition + "/wp-1#section-1-2",
          ),
        }),
      ]),
    });
    expect(first.title).not.toBe(third?.title);
    const receipts = new Set();
    for (const scope of [
      { stack: 1, edition, clause: null },
      { stack: 3, edition: stack3Edition, clause: null },
      { stack: 1, edition, clause: first.clauses[0].id },
      { stack: 3, edition: stack3Edition, clause: "1.2" },
    ]) {
      const res = await submit({ ...payload, ...scope, record });
      expect(res.status).toBe(201);
      const { receipt } = await res.json();
      receipts.add(receipt);
      const stored = send.mock.lastCall![0].input;
      expect(stored.Key).toBe(
        "private/spec-feedback/stack" + scope.stack + "/" + receipt + ".json",
      );
      expect(JSON.parse(stored.Body)).toMatchObject({
        ...scope,
        record,
        receipt,
      });
    }
    expect(receipts.size).toBe(4);
    for (const scope of [
      { stack: 3, edition, clause: null },
      { stack: 3, edition: stack3Edition, clause: first.clauses[0].id },
      { stack: 2, edition: "v0.1 · Rev NC", clause: null },
      { stack: 1, edition, clause: "1.2" },
    ])
      expect((await submit({ ...payload, ...scope, record })).status).toBe(400);
  },
);
