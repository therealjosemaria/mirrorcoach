import assert from "node:assert/strict";
import test from "node:test";

import worker from "../preview/pt-plus-live/worker/relay.mjs";

const FRONTEND = "https://pt-plus.example";
const EDGE = "https://pt-plus-relay.example";
const ORIGIN = "http://127.0.0.1:8709";
const KEY = "a".repeat(64);
const CLIENT = "b".repeat(64);
const COOKIE = "__Host-pt-plus-session=sample; Secure; HttpOnly; SameSite=Strict; Path=/";

function fixture(reply = () => Response.json({ok: true})) {
  const requests = [];
  const env = {
    PT_PLUS_FORWARD_KEY: KEY,
    PT_PLUS_INTERNAL_ORIGIN: ORIGIN,
    PT_PLUS_SERVICE: {
      fetch: async request => {
        requests.push(request);
        return reply(request);
      },
    },
  };
  return {
    env, requests,
    dispatch(path, {method = "GET", body, headers = {}, ...options} = {}) {
      const request = new Request(EDGE + path, {
        method, body,
        headers: {"X-PT-Forward-Key": KEY, "X-PT-Client": CLIENT, Origin: FRONTEND, ...headers},
        ...options,
      });
      return worker.fetch(request, env);
    },
  };
}

test("only the authorized relay can reach the configured private service", async () => {
  const check = fixture();
  for (const headers of [
    {"X-PT-Forward-Key": ""},
    {"X-PT-Forward-Key": "x".repeat(64)},
    {"X-PT-Client": "unauthenticated"},
    {Origin: "null"},
    {Origin: FRONTEND + "/"},
  ]) {
    const reply = await check.dispatch("/api/status", {headers});
    assert.equal(reply.status, 403);
    assert.equal(reply.headers.get("access-control-allow-origin"), null);
  }
  assert.equal(check.requests.length, 0);
  for (const value of ["", "https://example.com", "http://127.0.0.1:65536", ORIGIN + "/"]) {
    check.env.PT_PLUS_INTERNAL_ORIGIN = value;
    assert.equal((await check.dispatch("/api/status")).status, 503);
  }
  assert.equal(check.requests.length, 0);
});

test("unlisted paths, HTTP methods and arbitrary URL options stay outside the tunnel", async () => {
  const check = fixture();
  for (const [path, method] of [
    ["/", "GET"], ["/api/status?url=https://example.com", "GET"],
    ["/voice/state", "POST"], ["/api/status", "OPTIONS"], ["/api/preview-bootstrap", "GET"], ["/asr", "POST"],
    ["/replay/assets/marine.mp4", "GET"], ["/camera%2fframe", "POST"],
  ]) {
    assert.equal((await check.dispatch(path, {method})).status, 404);
  }
  assert.equal(check.requests.length, 0);
});

test("sets a browser session cookie only when creating a session and refreshes no-store status", async () => {
  const check = fixture(() => Response.json({ready: true}, {
    headers: {
      "Set-Cookie": COOKIE, "Cache-Control": "public, max-age=60", "Access-Control-Allow-Origin": "*",
      "Server": "private-source",
    },
  }));
  const created = await check.dispatch("/sessions", {
    method: "POST", headers: {"Content-Length": "0", "X-Forwarded-Host": "wrong.example"},
  });
  assert.equal(created.status, 200);
  assert.equal(created.headers.get("Set-Cookie"), COOKIE);
  assert.equal(created.headers.get("Cache-Control"), "no-store");
  assert.equal(created.headers.get("Access-Control-Allow-Origin"), null);
  assert.equal(created.headers.get("Server"), null);
  assert.deepEqual(await created.json(), {ready: true});
  const [opened] = check.requests;
  assert.equal(opened.url, ORIGIN + "/sessions");
  assert.equal(opened.redirect, "manual");
  assert.equal(opened.headers.get("Origin"), FRONTEND);
  assert.equal(opened.headers.get("X-PT-Forward-Key"), KEY);
  assert.equal(opened.headers.get("X-PT-Client"), CLIENT);
  assert.equal(opened.headers.get("X-Forwarded-Host"), null);
  assert.ok(opened.body, "zero-length POST still has a body");
  assert.equal((await opened.arrayBuffer()).byteLength, 0);
  const status = await check.dispatch("/api/status", {headers: {Cookie: "__Host-pt-plus-session=sample"}});
  assert.equal(status.headers.get("Set-Cookie"), null);
  assert.equal(check.requests[1].headers.get("Cookie"), "__Host-pt-plus-session=sample");
});

test("JPEG and PCM request sizes are capped in the relay, including streamed bodies", async () => {
  const check = fixture();
  const specs = [
    ["/camera/frame", 140_000, "image/jpeg"],
    ["/replay/frame", 140_000, "image/jpeg"],
    ["/voice/capture", 160_000, "application/octet-stream"],
    ["/replay/voice-capture", 160_000, "application/octet-stream"],
  ];
  for (const [path, limit, type] of specs) {
    const headers = {"Content-Type": type, "X-PT-Capture": "lease", "X-PT-Sequence": "123"};
    assert.equal((await check.dispatch(path, {method: "POST", body: new Uint8Array(limit + 1), headers})).status, 413);
    assert.equal((await check.dispatch(path, {method: "POST", body: new Uint8Array(12),
      headers: {...headers, "Content-Length": String(limit + 1)}})).status, 413);
    const valid = new Uint8Array(limit);
    valid[limit - 1] = 42;
    const accepted = await check.dispatch(path, {
      method: "POST", body: valid, headers: {...headers, "Content-Length": String(limit)},
    });
    assert.equal(accepted.status, 200);
    const upstream = check.requests.at(-1);
    assert.equal(upstream.url, ORIGIN + path);
    assert.equal(upstream.headers.get("Content-Type"), type);
    assert.equal(upstream.headers.get("X-PT-Sequence"), "123");
    assert.deepEqual(new Uint8Array(await upstream.arrayBuffer()), valid);
  }
  let canceled = false;
  const stream = new ReadableStream({
    start(controller) { controller.enqueue(new Uint8Array(2_049)); },
    cancel() { canceled = true; },
  });
  const denied = await check.dispatch("/sessions", {method: "POST", body: stream, duplex: "half"});
  assert.equal(denied.status, 413);
  assert.equal(canceled, true);
  assert.equal(check.requests.length, specs.length);
});

test("relays the opt-in landmark header only for live camera frames", async () => {
  const check = fixture();
  const request = {method:"POST", body:new Uint8Array([3,4]), headers:{
    "Content-Type":"application/vnd.ptplus.live-frames", "X-PT-Landmarks":"1",
  }};
  assert.equal((await check.dispatch("/camera/frame", request)).status, 200);
  assert.equal(check.requests[0].headers.get("X-PT-Landmarks"), "1");
  assert.equal((await check.dispatch("/replay/frame", request)).status, 400);
  assert.equal((await check.dispatch("/camera/open", request)).status, 400);
  assert.equal((await check.dispatch("/camera/frame", {...request,
    headers:{...request.headers, "X-PT-Landmarks":"0"}})).status, 400);
  assert.equal(check.requests.length, 1);
});

test("forwards bounded WAV bytes and retry status, and rejects redirects and invalid MIME", async () => {
  const wave = new Uint8Array([82, 73, 70, 70, 36, 0, 0, 0, 87, 65, 86, 69]);
  const check = fixture(request => {
    const path = new URL(request.url).pathname;
    if (path === "/voice/cue") return new Response(wave, {headers: {"Content-Type": "audio/wav"}});
    if (path === "/replay/voice-cue") return new Response(new Uint8Array(1_048_577), {
      headers: {"Content-Type": "audio/wav"},
    });
    if (path === "/voice/state") return Response.redirect("https://external.example/");
    if (path === "/sessions") return new Response("<html>Not an API response</html>", {
      headers: {"Content-Type": "text/html"},
    });
    return Response.json({}, {status: 429, headers: {"Retry-After": "12"}});
  });
  const audio = await check.dispatch("/voice/cue", {method: "POST", body: "1"});
  assert.equal(audio.status, 200);
  assert.equal(audio.headers.get("Content-Type"), "audio/wav");
  assert.deepEqual(new Uint8Array(await audio.arrayBuffer()), wave);
  const retry = await check.dispatch("/api/status");
  assert.equal(retry.status, 429);
  assert.equal(retry.headers.get("Retry-After"), "12");
  for (const [path, method] of [
    ["/replay/voice-cue", "POST"], ["/voice/state", "GET"], ["/sessions", "POST"],
  ]) {
    const failed = await check.dispatch(path, {method});
    assert.equal(failed.status, 502);
    assert.equal(failed.headers.get("Location"), null);
    assert.deepEqual(await failed.json(), {});
  }
});
