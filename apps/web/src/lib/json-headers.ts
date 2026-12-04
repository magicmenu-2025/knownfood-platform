export async function jsonHeaders(body: string, key = "") {
  const bytes = new Uint8Array(
    await crypto.subtle.digest("SHA-256", new TextEncoder().encode(body)),
  );
  return {
    "Content-Type": "application/json",
    "x-amz-content-sha256": Array.from(bytes, (b) =>
      b.toString(16).padStart(2, "0"),
    ).join(""),
    ...(key ? { "X-API-Key": key } : {}),
  };
}
