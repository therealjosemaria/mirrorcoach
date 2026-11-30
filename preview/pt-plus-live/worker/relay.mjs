const MAX_JSON_OR_WAV = 1_048_576;
const MAX_CONTROL = 2_048;
const MAX_JPEG = 140_000;
const MAX_PCM = 160_000;
const SESSION_PATH = "/sessions";
const SECRET_SHAPE = /^[A-Za-z0-9_-]{32,128}$/;
const CLIENT_SHAPE = /^[0-9a-f]{64}$/;
const LENGTH_SHAPE = /^(0|[1-9][0-9]{0,7})$/;

const READ_ROUTES = new Set(["/api/status", "/voice/state", "/replay/catalogue"]);
const WRITE_ROUTES = new Set([
  SESSION_PATH, "/squats", "/save-plan", "/begin", "/next-set", "/finish", "/new-workout",
  ...["open", "switch", "frame", "close"].map(action => "/camera/" + action),
  ...[
    "enable", "mic", "mute", "count", "request", "retry-plan", "cue", "ended", "cancel", "arm", "capture",
  ].map(action => "/voice/" + action),
  ...[
    "open", "frame", "close", "voice-enable", "voice-state", "voice-cue", "voice-ended", "voice-cancel",
    "voice-request", "voice-arm", "voice-capture", "pause", "resume", "next-set", "save-plan", "begin", "finish",
  ].map(action => "/replay/" + action),
]);

const APP_HEADERS = [
  "content-type", "cookie", "origin", "x-pt-capture", "x-pt-client", "x-pt-forward-key",
  "x-pt-frame-time", "x-pt-replay", "x-pt-replay-mode", "x-pt-reps", "x-pt-sequence", "x-pt-sets",
  "x-pt-spoken-count", "x-voice-mode", "x-voice-prompt", "x-voice-session", "x-voice-turn",
];

class BodyRejected extends Error {}

function deny(status) {
  return Response.json({}, {
    status, headers: {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
  });
}

function compatibleOrigin(origin) {
  if (!origin) return false;
  try {
    const url = new URL(origin);
    return url.protocol === "https:" && url.origin === origin;
  } catch {
    return false;
  }
}

function validKey(actual, expected) {
  if (!actual || !SECRET_SHAPE.test(actual) || actual.length !== expected.length) return false;
  const encoder = new TextEncoder();
  const supplied = encoder.encode(actual);
  const configured = encoder.encode(expected);
  if (typeof globalThis.crypto?.subtle.timingSafeEqual === "function") {
    return globalThis.crypto.subtle.timingSafeEqual(supplied, configured);
  }
  // Standard Fetch runtimes used for local tests lack Cloudflare's native equality API.
  let difference = 0;
  for (let i = 0; i < supplied.length; i++) difference |= supplied[i] ^ configured[i];
  return difference === 0;
}

function bodyLimit(path) {
  if (path === "/camera/frame" || path === "/replay/frame") return MAX_JPEG;
  if (path === "/voice/capture" || path === "/replay/voice-capture") return MAX_PCM;
  return MAX_CONTROL;
}

async function boundedBytes(message, maximum) {
  const lengthHeader = message.headers.get("Content-Length");
  if (lengthHeader !== null && (!LENGTH_SHAPE.test(lengthHeader) || Number(lengthHeader) > maximum)) {
    throw new BodyRejected();
  }
  if (!message.body) {
    if (lengthHeader !== null && lengthHeader !== "0") throw new BodyRejected();
    return new Uint8Array();
  }
  const reader = message.body.getReader();
  const chunks = [];
  let size = 0;
  try {
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > maximum || (lengthHeader !== null && size > Number(lengthHeader))) throw new BodyRejected();
      chunks.push(value);
    }
    if (lengthHeader !== null && Number(lengthHeader) !== size) throw new BodyRejected();
  } catch (error) {
    void reader.cancel().catch(() => {});
    throw error;
  } finally {
    reader.releaseLock();
  }
  const bytes = new Uint8Array(size);
  let start = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, start);
    start += chunk.byteLength;
  }
  return bytes;
}

async function relay(request, env) {
  const {PT_PLUS_SERVICE: service, PT_PLUS_FORWARD_KEY: secret, PT_PLUS_INTERNAL_ORIGIN: origin} = env;
  if (!service?.fetch || typeof secret !== "string" || !SECRET_SHAPE.test(secret) ||
      typeof origin !== "string" || !/^http:\/\/127\.0\.0\.1:[1-9][0-9]{0,4}$/.test(origin)) {
    return deny(503);
  }
  try {
    if (new URL(origin).origin !== origin) return deny(503);
  } catch {
    return deny(503);
  }
  if (!validKey(request.headers.get("X-PT-Forward-Key"), secret) ||
      !CLIENT_SHAPE.test(request.headers.get("X-PT-Client") ?? "") ||
      !compatibleOrigin(request.headers.get("Origin"))) {
    return deny(403);
  }
  const url = new URL(request.url);
  const {pathname: path} = url;
  const get = request.method === "GET" && READ_ROUTES.has(path);
  const post = request.method === "POST" && WRITE_ROUTES.has(path);
  if (url.search || (!get && !post)) return deny(404);
  if (request.headers.has("Content-Encoding") || request.headers.has("Transfer-Encoding")) return deny(400);
  const headers = new Headers();
  const landmarks = request.headers.get("x-pt-landmarks");
  if (landmarks !== null) {
    if (!post || path !== "/camera/frame" || landmarks !== "1") return deny(400);
    headers.set("x-pt-landmarks", landmarks);
  }
  for (const name of APP_HEADERS) {
    const value = request.headers.get(name);
    if (value === null) continue;
    if (value.length > (name === "cookie" ? 4096 : 512)) return deny(400);
    headers.set(name, value);
  }

  let body;
  try {
    if (post) body = await boundedBytes(request, bodyLimit(path));
  } catch (error) {
    return deny(error instanceof BodyRejected ? 413 : 400);
  }
  try {
    // A fixed byte body lets Workers supply the exact length expected by the Pi.
    const upstream = new Request(origin + path, {method: request.method, headers, body, redirect: "manual"});
    const reply = await service.fetch(upstream);
    if (reply.status >= 300 && reply.status <= 399) return deny(502);
    if ([204, 205].includes(reply.status)) {
      return new Response(null, {status: reply.status, headers: {"Cache-Control": "no-store"}});
    }
    const type = reply.headers.get("Content-Type") ?? "";
    if (!/^(application\/json|audio\/wav)(?:$|;)/.test(type)) return deny(502);
    const payload = await boundedBytes(reply, MAX_JSON_OR_WAV);
    const returned = new Headers({
      "Cache-Control": "no-store", "Content-Type": type, "X-Content-Type-Options": "nosniff",
    });
    const retry = reply.headers.get("Retry-After");
    if (retry && /^[0-9]{1,6}$/.test(retry)) returned.set("Retry-After", retry);
    if (path === SESSION_PATH && reply.status < 300) {
      const cookie = reply.headers.get("Set-Cookie");
      if (cookie) returned.set("Set-Cookie", cookie);
    }
    return new Response(payload, {status: reply.status, headers: returned});
  } catch {
    return deny(502);
  }
}

export default {fetch: relay};
