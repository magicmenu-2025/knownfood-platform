import WebSocket from "ws";
import type { ClientRequest, IncomingMessage } from "node:http";
import { websocketBase } from "@/lib/server";
export const dynamic = "force-dynamic";
// A browser cannot set X-API-Key on a WebSocket upgrade. The fetch stream retains
// browser cancellation and the upstream connection uses the kitchen's required header.
export async function GET(
  req: Request,
  { params }: { params: Promise<{ twinId: string }> },
) {
  const { twinId } = await params,
    key = req.headers.get("x-api-key");
  if (!key || !/^([a-f0-9]{8}-)([a-f0-9]{4}-){3}[a-f0-9]{12}$/i.test(twinId))
    return new Response(null, { status: key ? 400 : 401 });
  const ws = new WebSocket(
    process.env.LIBREKITCHEN_WS_TRANSPORT === "apigateway"
      ? websocketBase() + "/?twin_id=" + encodeURIComponent(twinId)
      : websocketBase() + "/v1/telemetry/stream/" + twinId,
    {
      headers: { "X-API-Key": key },
      handshakeTimeout: 7000,
      maxPayload: 65536,
    },
  );
  const encoder = new TextEncoder();
  let finished = false,
    controller: ReadableStreamDefaultController<Uint8Array>,
    deadline: ReturnType<typeof setTimeout>;
  const removeSocketListeners = () => {
    ws.off("error", onError);
    ws.off("close", onClose);
  };
  function finish(
    event?: "ACCESS_DENIED" | "STREAM_OVERFLOW",
    canceled = false,
  ) {
    if (finished) return;
    finished = true;
    clearTimeout(deadline);
    req.signal.removeEventListener("abort", onAbort);
    ws.off("message", onMessage);
    ws.off("unexpected-response", onUnexpectedResponse);
    if (!canceled) {
      if (event)
        controller.enqueue(encoder.encode(JSON.stringify({ type: event }) + "\n"));
      controller.close();
    }
    // A canceled CONNECTING socket can emit error before close. Retain those
    // handlers until close so termination never creates an unhandled error.
    if (ws.readyState === WebSocket.CLOSED) removeSocketListeners();
    else ws.terminate();
  }
  function onAbort() {
    finish();
  }
  function onError() {
    finish();
  }
  function onClose(code: number) {
    finish(code === 1008 ? "ACCESS_DENIED" : undefined);
    removeSocketListeners();
  }
  function onMessage(data: WebSocket.RawData) {
    if (finished) return;
    if ((controller.desiredSize ?? 0) <= 0) {
      finish("STREAM_OVERFLOW");
      return;
    }
    controller.enqueue(encoder.encode(data.toString() + "\n"));
  }
  function onUnexpectedResponse(_: ClientRequest, res: IncomingMessage) {
    finish(
      res.statusCode === 401 || res.statusCode === 403
        ? "ACCESS_DENIED"
        : undefined,
    );
    res.destroy();
  }
  const stream = new ReadableStream<Uint8Array>(
    {
      start(streamController) {
        controller = streamController;
        ws.on("message", onMessage);
        ws.on("unexpected-response", onUnexpectedResponse);
        ws.on("error", onError);
        ws.on("close", onClose);
        // The deployed web Lambda has a 30-second timeout. End this response
        // early enough to flush it; the browser reconnects after clean EOF.
        deadline = setTimeout(() => finish(), 25000);
        if (req.signal.aborted) onAbort();
        else req.signal.addEventListener("abort", onAbort, { once: true });
      },
      cancel() {
        finish(undefined, true);
      },
    },
    { highWaterMark: 256 },
  );
  return new Response(stream, {
    headers: {
      "Content-Type": "application/x-ndjson",
      "Cache-Control": "no-store, no-transform",
      "X-Accel-Buffering": "no",
    },
  });
}
