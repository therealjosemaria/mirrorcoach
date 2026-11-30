const {test} = require("node:test");
const assert = require("node:assert/strict");

const origin = "https://pt-plus.example";
const upstream = "https://relay.example";
const key = "k".repeat(48);
const env = {PT_PLUS_PUBLIC_ORIGIN: origin, PT_PLUS_GATEWAY_ORIGIN: upstream, PT_PLUS_FORWARD_KEY: key};
const token = "__Host-pt-workout=" + "a".repeat(64);
const cookie = token + "; Path=/; Secure; HttpOnly; SameSite=Strict";
async function invoke(path, options = {}, forward = () => assert.fail("request forwarded"), config = env) {
  const api = await import("../preview/pt-plus-live/api/pt-plus-gateway.mjs");
  const {method = "GET", headers = {}, body} = options;
  return api.gateway(new Request(origin + path, {
    method, body, headers: {"x-forwarded-for": "203.0.113.4", ...headers},
  }), config, forward);
}

test("anonymous creation reaches one fixed gateway and relays a host-only cookie without caching", async () => {
  const response = await invoke("/api/pt-plus-gateway?route=sessions", {
    method: "POST", body: "", headers: {origin, "sec-fetch-site": "same-origin",
      "x-pt-forward-key": "untrusted", "x-pt-client": "bad", authorization: "must not leave", cookie: "other=5"},
  }, async (url, req) => {
    assert.equal(url, upstream + "/sessions");
    assert.equal(req.body.byteLength, 0);
    assert.equal(req.method, "POST");
    assert.equal(req.redirect, "error");
    assert.equal(req.headers.get("origin"), origin);
    assert.equal(req.headers.get("x-pt-forward-key"), key);
    assert.match(req.headers.get("x-pt-client"), /^[a-f0-9]{64}$/);
    assert.equal(req.headers.get("cookie"), null);
    assert.equal(req.headers.get("authorization"), null);
    return Response.json({revision: "1".repeat(40)}, {status: 201, headers: {"set-cookie": cookie}});
  });
  assert.equal(response.status, 201);
  assert.equal(response.headers.get("set-cookie"), cookie);
  assert.match(response.headers.get("cache-control"), /no-store/);
});

test("refuses unauthorized origin, non-allowlisted paths, unloaded environment and duplicate cookies", async () => {
  const cases = [
    ["/api/pt-plus/sessions", {method:"POST", body:""}, 403],
    ["/api/pt-plus/sessions", {method:"POST", body:"", headers:{origin:"https://other.example"}}, 403],
    ["/api/pt-plus/sessions", {method:"POST", body:"", headers:{origin, "sec-fetch-site":"cross-site"}}, 403],
    ["/api/pt-plus/api/status", {}, 401],
    ["/api/pt-plus/api/status", {headers:{cookie: token + "; " + token}}, 403],
    ["/api/pt-plus/replay/assets/emily.mp4", {headers:{cookie: token}}, 404],
    ["/api/pt-plus-gateway?route=%2f%2foutside.example", {headers:{cookie: token}}, 404],
    ["/api/pt-plus/api/status?route=voice/state", {headers:{cookie: token}}, 404],
    ["/api/pt-plus-gateway?route=api/status&route=voice/state", {headers:{cookie: token}}, 404],
    ["/api/pt-plus/api/status", {headers:{cookie: token, "x-forwarded-for":"1.2.3.4, 5.6.7.8"}}, 503],
    ["/api/pt-plus/api/status", {headers:{cookie: token}}, 503, {PT_PLUS_GATEWAY_ORIGIN: upstream}],
  ];
  for (const [path, options, status, config] of cases) {
    assert.equal((await invoke(path, options, undefined, config)).status, status, path);
  }
});

test("refuses former replay routes and direct function access before forwarding", async () => {
  const headers = {origin, cookie: token, "sec-fetch-site": "same-origin", "x-pt-replay": "a".repeat(32)};
  const post = {method: "POST", headers, body: ""};
  const cases = [
    ["/api/pt-plus/replay/catalogue", {headers}],
    ["/api/pt-plus-gateway?route=replay%2Fcatalogue", {headers}],
    ["/api/pt-plus/replay/open", post],
    ["/api/pt-plus/replay/frame", post],
    ["/api/pt-plus/replay/close", post],
    ["/api/pt-plus-gateway?route=replay%2Fframe", post],
  ];
  for (const [path, options] of cases) {
    assert.equal((await invoke(path, options)).status, 404, path);
  }
});

test("bounds media and forwards only the valid workout cookie, type and app headers", async () => {
  const consistent = {origin, cookie: "unrelated=1; " + token, "content-type":"image/jpeg",
    "x-pt-sequence":"3", "x-pt-capture":"lease", "x-unrelated":"omit"};
  const path = "/api/pt-plus/camera/frame";
  const oversize = await invoke(path, {method:"POST", headers:consistent, body:new Uint8Array(140001)});
  assert.equal(oversize.status, 413);
  const resp = await invoke(path, {method:"POST", headers:consistent, body:new Uint8Array([3,4])}, async (url, req) => {
    assert.equal(url, upstream + "/camera/frame");
    assert.equal(req.headers.get("cookie"), token);
    assert.equal(req.headers.get("content-type"), "image/jpeg");
    assert.equal(req.headers.get("x-pt-sequence"), "3");
    assert.equal(req.headers.get("x-unrelated"), null);
    assert.deepEqual([...req.body], [3,4]);
    return Response.json({sequence:3});
  });
  assert.deepEqual(await resp.json(), {sequence:3});
});

test("forwards only an explicit live-frame landmarks opt-in", async () => {
  const live = "/api/pt-plus/camera/frame";
  const request = {method:"POST", body:new Uint8Array([3,4]), headers:{origin, cookie:token,
    "content-type":"application/vnd.ptplus.live-frames", "x-pt-landmarks":"1"}};
  const response = await invoke(live, request, async (url, init) => {
    assert.equal(url, upstream + "/camera/frame");
    assert.equal(init.headers.get("x-pt-landmarks"), "1");
    return Response.json({frames:[{sequence:0, landmarks:[[.5, .2]]}]});
  });
  assert.deepEqual(await response.json(), {frames:[{sequence:0, landmarks:[[.5, .2]]}]});
  assert.match(response.headers.get("cache-control"), /no-store/);
  assert.equal((await invoke("/api/pt-plus/camera/open", request)).status, 400);
  for (const flag of ["0", "1, 1", "yes"]) {
    assert.equal((await invoke(live, {...request, headers:{...request.headers, "x-pt-landmarks":flag}})).status, 400);
  }
});

test("retains retry advice and rejects redirects or untrusted session response headers", async () => {
  const path = "/api/pt-plus/sessions";
  const options = {method:"POST", body:"", headers:{origin}};
  const busy = await invoke(path, options, async () => Response.json({}, {status:429, headers:{"retry-after":"12"}}));
  assert.equal(busy.status, 429);
  assert.equal(busy.headers.get("retry-after"), "12");
  const redirect = await invoke(path, options, async () => Response.redirect("https://untrusted.example/"));
  assert.equal(redirect.status, 502);
  const wrong = await invoke(path, options, async () => Response.json({}, {headers:{"set-cookie":cookie+"; Domain=other.example"}}));
  assert.equal(wrong.status, 502);
  assert.equal(wrong.headers.get("set-cookie"), null);
});
