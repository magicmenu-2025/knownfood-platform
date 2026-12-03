import WebSocket from "ws";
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
  const ws = new WebSocket(process.env.LIBREKITCHEN_WS_TRANSPORT === "apigateway"
      ? websocketBase() + "/?twin_id=" + encodeURIComponent(twinId)
      : websocketBase() + "/v1/telemetry/stream/" + twinId, {
    headers: { "X-API-Key": key },
    handshakeTimeout: 7000,
    maxPayload: 65536,
  });
  const encoder = new TextEncoder();
  let canceled = false,
    denied = false;
  const stop = () => {
    canceled = true;
    ws.terminate();
  };
  const stream = new ReadableStream<Uint8Array>(
    {
      start(controller) {
        ws.on("message", (data) => {
          if (canceled) return;
          if ((controller.desiredSize ?? 0) <= 0) {
            ws.terminate();
            return;
          }
          controller.enqueue(encoder.encode(data.toString() + "\n"));
        });
        ws.on("unexpected-response", (_, res) => {
          denied = res.statusCode === 401 || res.statusCode === 403;
          res.destroy();
          ws.terminate();
        });
        ws.on("error", () => ws.terminate());
        ws.on("close", (code) => {
          req.signal.removeEventListener("abort", stop);
          if (canceled) return;
          if (denied || code === 1008)
            controller.enqueue(encoder.encode('{"type":"ACCESS_DENIED"}\n'));
          controller.close();
        });
        if (req.signal.aborted) stop();
        else req.signal.addEventListener("abort", stop, { once: true });
      },
      cancel: stop,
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
