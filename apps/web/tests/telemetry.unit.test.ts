import type { EventEmitter } from "node:events";
import { afterEach, beforeEach, expect, it, vi, type Mock } from "vitest";
import { GET } from "../src/app/api/telemetry/[twinId]/route";

vi.mock("server-only", () => ({}));

type Socket = EventEmitter & {
  readyState: number;
  url: string;
  terminate: Mock<() => void>;
};
const state = vi.hoisted(() => ({ sockets: [] as Socket[] }));
vi.mock("ws", async () => {
  const { EventEmitter } = await import("node:events");
  class TestSocket extends EventEmitter {
    static CLOSED = 3;
    readyState = 1;
    terminate = vi.fn(() => {
      this.readyState = TestSocket.CLOSED;
      this.emit("close", 1006);
    });
    constructor(public url: string) {
      super();
      state.sockets.push(this);
    }
  }
  return { default: TestSocket };
});

const twin = "00000000-0000-4000-8000-000000000001";
const context = () => ({ params: Promise.resolve({ twinId: twin }) });
const request = (signal?: AbortSignal) =>
  new Request("https://knowingfood.org/api/telemetry/" + twin, {
    headers: { "x-api-key": "test-workspace-key" },
    signal,
  });
function expectReleased(socket: Socket) {
  expect(socket.readyState).toBe(3);
  expect(socket.eventNames()).toEqual([]);
  expect(vi.getTimerCount()).toBe(0);
}

beforeEach(() => {
  vi.useFakeTimers();
  state.sockets.length = 0;
  vi.stubEnv("LIBREKITCHEN_WS_URL", "wss://runtime-kitchen.example");
});
afterEach(() => {
  for (const socket of state.sockets) {
    if (socket.readyState !== 3) socket.terminate();
  }
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
});

it("ends the stream within 25 seconds and permits the next authenticated connection", async () => {
  const response = await GET(request(), context()),
    socket = state.sockets[0],
    reader = response.body!.getReader();
  expect(socket.url).toBe(
    "wss://runtime-kitchen.example/v1/telemetry/stream/" + twin,
  );
  socket.emit("message", Buffer.from('{"sample":42}'));
  expect(new TextDecoder().decode((await reader.read()).value)).toBe('{"sample":42}\n');
  const pending = reader.read();
  await vi.advanceTimersByTimeAsync(24999);
  expect(socket.terminate).not.toHaveBeenCalled();
  await vi.advanceTimersByTimeAsync(1);
  expect(await pending).toEqual({ value: undefined, done: true });
  expectReleased(socket);
  const reconnected = await GET(request(), context());
  expect(state.sockets).toHaveLength(2);
  state.sockets[1].emit("message", Buffer.from('{"sample":43}'));
  state.sockets[1].readyState = 3;
  state.sockets[1].emit("close", 1000);
  expect(await reconnected.text()).toBe('{"sample":43}\n');
  expectReleased(state.sockets[1]);
});

it("closes a pending reader and removes the abort handler on browser cancellation", async () => {
  const abort = new AbortController(),
    req = request(abort.signal),
    remove = vi.spyOn(req.signal, "removeEventListener"),
    response = await GET(req, context()),
    reader = response.body!.getReader(),
    pending = reader.read();
  abort.abort();
  expect(await pending).toEqual({ value: undefined, done: true });
  expect(remove).toHaveBeenCalledWith("abort", expect.any(Function));
  expect(state.sockets[0].terminate).toHaveBeenCalledOnce();
  expectReleased(state.sockets[0]);
});

it("cleans up an already aborted request without leaving its stream open", async () => {
  const abort = new AbortController();
  abort.abort();
  const response = await GET(request(abort.signal), context());
  expect(await response.text()).toBe("");
  expectReleased(state.sockets[0]);
});

it("releases a canceled reader and safely handles a connecting socket's delayed error", async () => {
  const response = await GET(request(), context()),
    socket = state.sockets[0];
  socket.readyState = 0;
  socket.terminate.mockImplementationOnce(() => {
    socket.readyState = 2;
  });
  await response.body!.cancel();
  expect(vi.getTimerCount()).toBe(0);
  expect(socket.listenerCount("message")).toBe(0);
  expect(socket.listenerCount("unexpected-response")).toBe(0);
  expect(() => socket.emit("error", new Error("Handshake canceled"))).not.toThrow();
  socket.readyState = 3;
  socket.emit("close", 1006);
  expectReleased(socket);
});

it.each([401, 403])("forwards a %s handshake denial before releasing the socket", async (statusCode) => {
  const response = await GET(request(), context()),
    socket = state.sockets[0],
    destroy = vi.fn();
  socket.emit("unexpected-response", {}, { statusCode, destroy });
  expect(await response.text()).toBe('{"type":"ACCESS_DENIED"}\n');
  expect(destroy).toHaveBeenCalledOnce();
  expectReleased(socket);
});

it("forwards a policy-close denial and clears the deadline on upstream close", async () => {
  const response = await GET(request(), context()),
    socket = state.sockets[0];
  socket.readyState = 3;
  socket.emit("close", 1008);
  expect(await response.text()).toBe('{"type":"ACCESS_DENIED"}\n');
  expect(socket.terminate).not.toHaveBeenCalled();
  expectReleased(socket);
});

it("closes the response and clears resources after a socket error", async () => {
  const response = await GET(request(), context()),
    socket = state.sockets[0];
  socket.emit("error", new Error("Connection lost"));
  expect(await response.text()).toBe("");
  expectReleased(socket);
});

it("reports a bounded-buffer gap before disconnecting a slow reader", async () => {
  const response = await GET(request(), context()),
    socket = state.sockets[0];
  for (let index = 0; index < 257; index++) {
    socket.emit("message", Buffer.from(JSON.stringify({ sample: index })));
  }
  const lines = (await response.text()).trimEnd().split("\n");
  expect(lines).toHaveLength(257);
  expect(lines.at(-1)).toBe('{"type":"STREAM_OVERFLOW"}');
  expectReleased(socket);
});
