import { createHmac } from "node:crypto";
import { isIP } from "node:net";

export const GET_ROUTES = new Set(["/api/status", "/voice/state", "/replay/catalogue"]);
export const POST_ROUTES = new Set([
  "/sessions", "/squats", "/save-plan", "/begin", "/next-set", "/finish", "/new-workout",
  ...["open", "switch", "frame", "close"].map(action => "/camera/" + action),
  ...[
    "enable", "mic", "mute", "count", "request", "retry-plan", "cue", "ended", "cancel", "arm", "capture",
  ].map(action => "/voice/" + action),
  ...[
    "open", "frame", "close", "voice-enable", "voice-state", "voice-cue", "voice-ended", "voice-cancel",
    "voice-request", "voice-arm", "voice-capture", "pause", "resume", "next-set", "save-plan", "begin", "finish",
  ].map(action => "/replay/" + action),
]);

const CONTROL_HEADERS = [
  "content-type", "x-pt-capture", "x-pt-sequence", "x-pt-frame-time", "x-pt-replay",
  "x-pt-reps", "x-pt-sets", "x-pt-replay-mode", "x-pt-spoken-count", "x-voice-session",
  "x-voice-prompt", "x-voice-mode", "x-voice-turn",
];
const SESSION_NAME = "__Host-pt-workout";
const SESSION_PAIR = /^__Host-pt-workout=[a-zA-Z0-9_-]{43,64}$/;
const PREFIX = "/api/pt-plus/";
const FUNCTION = "/api/pt-plus-gateway";
const COOKIE_ATTRIBUTES = /^; Path=\/; Secure; HttpOnly; SameSite=Strict(?:; Max-Age=[1-9][0-9]{0,4})?$/i;

function httpsOrigin(value) {
  try {
    const url = new URL(value);
    return url.protocol === "https:" && url.origin === value && url.hostname.includes(".") &&
      /^[a-z0-9.-]+$/.test(url.hostname) && !isIP(url.hostname) ? value : null;
  } catch {
    return null;
  }
}

function route(url) {
  const captures = url.searchParams.getAll("route");
  if ([...url.searchParams].length !== captures.length || captures.length > 1) return null;
  if (url.pathname.startsWith(PREFIX)) {
    const name = url.pathname.slice(PREFIX.length);
    return captures.length === 0 || captures[0] === name ? "/" + name : null;
  }
  return url.pathname === FUNCTION && captures.length === 1 ? "/" + captures[0] : null;
}

function responseHeaders() {
  return {
    "cache-control": "private, no-store",
    "cdn-cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
  };
}

function problem(status, message) {
  return Response.json({message}, {status, headers: responseHeaders()});
}

function sessionCookie(header) {
  if (!header) return null;
  const matches = header.split(";").map(value => value.trim())
    .filter(value => value.split("=")[0].trim() === SESSION_NAME);
  if (!matches.length) return null;
  return matches.length === 1 && SESSION_PAIR.test(matches[0]) ? matches[0] : false;
}

async function readBounded(message, limit) {
  const declared = message.headers.get("content-length");
  if (declared !== null && (!/^\d{1,8}$/.test(declared) || Number(declared) > limit)) {
    throw new RangeError("Body too large");
  }
  if (!message.body) return new Uint8Array();
  const reader = message.body.getReader();
  const parts = [];
  let size = 0;
  try {
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      size += value.length;
      if (size > limit) throw new RangeError("Body too large");
      parts.push(value);
    }
  } catch (error) {
    await reader.cancel().catch(() => {});
    throw error;
  }
  const bytes = new Uint8Array(size);
  let position = 0;
  for (const part of parts) {
    bytes.set(part, position);
    position += part.length;
  }
  return bytes;
}

export async function gateway(request, env = process.env, forward = fetch) {
  const origin = httpsOrigin(env.PT_PLUS_PUBLIC_ORIGIN);
  const upstream = httpsOrigin(env.PT_PLUS_GATEWAY_ORIGIN);
  const key = env.PT_PLUS_FORWARD_KEY;
  if (!origin || !upstream || origin === upstream || !/^[A-Za-z0-9_-]{32,128}$/.test(key ?? "")) {
    return problem(503, "The workout service is not connected.");
  }
  const url = new URL(request.url);
  const path = route(url);
  const post = request.method === "POST";
  const get = request.method === "GET";
  if (url.origin !== origin || (post ? !POST_ROUTES.has(path) : !get || !GET_ROUTES.has(path))) {
    return problem(404, "This workout route is unavailable.");
  }
  const suppliedOrigin = request.headers.get("origin");
  const site = request.headers.get("sec-fetch-site");
  if (((post || suppliedOrigin !== null) && suppliedOrigin !== origin) ||
      (site && site !== "same-origin")) {
    return problem(403, "Open PT Plus from its workout page.");
  }
  const address = request.headers.get("x-forwarded-for");
  if (!isIP(address ?? "")) return problem(503, "The workout connection could not be verified.");
  const cookie = sessionCookie(request.headers.get("cookie"));
  if (cookie === false) return problem(403, "Open a fresh PT Plus session.");
  if (!cookie && path !== "/sessions") return problem(401, "Your workout session has expired.");

  const headers = new Headers({
    origin,
    "x-pt-forward-key": key,
    "x-pt-client": createHmac("sha256", key).update("pt-plus-client\0" + address).digest("hex"),
  });
  if (cookie) headers.set("cookie", cookie);
  const landmarks = request.headers.get("x-pt-landmarks");
  if (landmarks !== null) {
    if (!post || path !== "/camera/frame" || landmarks !== "1") {
      return problem(400, "Invalid live camera landmark request.");
    }
    headers.set("x-pt-landmarks", landmarks);
  }
  for (const name of CONTROL_HEADERS) {
    const value = request.headers.get(name);
    if (value !== null) {
      if (value.length > 160) return problem(400, "Invalid workout request.");
      headers.set(name, value);
    }
  }
  let body;
  if (post) {
    const limit = path === "/sessions" ? 0 : path.endsWith("/frame") ? 140000 :
      path.endsWith("/capture") || path.endsWith("/voice-capture") ? 160000 : 4096;
    if (request.headers.has("content-encoding")) return problem(415, "Unsupported workout request.");
    try {
      body = await readBounded(request, limit);
    } catch (error) {
      return problem(error instanceof RangeError ? 413 : 400, "Invalid workout request body.");
    }
  }
  try {
    const response = await forward(upstream + path, {
      method: request.method,
      headers,
      body,
      redirect: "error",
      cache: "no-store",
      signal: AbortSignal.timeout(10000),
    });
    const output = new Headers(responseHeaders());
    const type = response.headers.get("content-type");
    if (!type || !/^(application\/json(?:; charset=utf-8)?|audio\/wav)$/i.test(type) ||
        response.status < 200 || response.status >= 300 && response.status < 400) {
      return problem(502, "The workout service returned an invalid response.");
    }
    output.set("content-type", type);
    const retry = response.headers.get("retry-after");
    if (/^[1-9][0-9]{0,3}$/.test(retry ?? "")) output.set("retry-after", retry);
    const setCookie = response.headers.get("set-cookie");
    if (setCookie !== null) {
      const end = setCookie.indexOf(";");
      if (path !== "/sessions" || !response.ok || end < 0 ||
          !SESSION_PAIR.test(setCookie.slice(0, end)) || !COOKIE_ATTRIBUTES.test(setCookie.slice(end))) {
        return problem(502, "The workout service returned an invalid session.");
      }
      output.set("set-cookie", setCookie);
    }
    const bytes = await readBounded(response, 650000);
    return new Response(bytes, {status: response.status, headers: output});
  } catch {
    return problem(503, "The workout service is temporarily unavailable.");
  }
}

export function GET(request) {
  return gateway(request);
}

export function POST(request) {
  return gateway(request);
}
