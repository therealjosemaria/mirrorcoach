const assert = require("node:assert/strict");
const fs = require("node:fs");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync("preview/pt-plus-live/preview-transport.js", "utf-8");
const publicSource = fs.readFileSync("preview/pt-plus-live/public-transport.js", "utf-8");
const origin = "https://workout-pi.example-tailnet.ts.net:18471";
const revision = "a".repeat(40);
const tickets = {voice_session: "b".repeat(32), replay_session: "c".repeat(32), revision};
const settle = () => new Promise(resolve => setImmediate(resolve));

function setup(respond, {publicMode = false, replayActive = false, storage = new Map()} = {}) {
  const calls = [];
  const events = [];
  const gate = {hidden: false};
  const status = {textContent: ""};
  const retry = {hidden: true, addEventListener(_type, fn) { this.click = fn; }};
  const app = {hidden: true, hasAttribute(name) { return name === "data-manual-camera" && !replayActive; }};
  const voice = {content: ""};
  const replay = {content: ""};
  const notice = {hidden: true};
  const noticeStatus = {textContent: ""};
  const reload = {hidden: true, addEventListener(_type, fn) { this.click = fn; }};
  const media = {stopped: 0, reloaded: 0};
  const replayStop = {disabled: false, click() { media.stopped++; }};
  const replayStart = {disabled: false, focus() {}};
  const document = {
    getElementById(id) {
      return {
        "preview-connect": gate, "preview-connection": status, "preview-retry": retry,
        "public-connection-notice": notice, "public-connection-status": noticeStatus, "public-session-reload": replayActive ? reload : null,
        stop: replayActive ? replayStop : undefined,
        start: replayActive ? replayStart : undefined,
      }[id];
    },
    querySelector(selector) {
      return {"main[data-preview-app]": app, 'meta[name="voice-session"]': voice, 'meta[name="replay-session"]': replay}[selector];
    },
  };
  const window = {
    ptPlusPreviewConfig: publicMode ? {revision} : {piOrigin: origin, revision},
    location: {reload() { media.reloaded++; }},
    dispatchEvent(event) { events.push(event.type); if (!replayActive && event.type === "pt-camera-stop-request") media.stopped++; },
    sessionStorage: {
      getItem: key => storage.get(key),
      setItem: (key, value) => storage.set(key, value),
      removeItem: key => storage.delete(key),
    },
    fetch(url, options) {
      calls.push({url, options});
      return respond(url, options);
    },
  };
  const context = vm.createContext({window, document, AbortSignal, Event, setTimeout});
  if (publicMode) vm.runInContext(publicSource, context);
  vm.runInContext(source, context);
  return {client: window.ptPlusPreview, calls, events, gate, status, retry, app, voice, replay,
          notice, noticeStatus, reload, media, publicConnection: window.ptPlusPublicConnection};
}

const bootstrap = value => ({ok: true, json: async () => value, clone() { return bootstrap(value); }});

test("preview waits for an exact owner-authorized response before opening controls", async () => {
  const env = setup(() => bootstrap(tickets));
  assert.equal(env.app.hidden, true);
  assert.equal(env.voice.content, "");
  await env.client.ready;
  assert.equal(env.app.hidden, false);
  assert.equal(env.gate.hidden, true);
  assert.equal(env.retry.hidden, true);
  assert.equal(env.voice.content, tickets.voice_session);
  assert.equal(env.replay.content, tickets.replay_session);
  assert.equal(env.calls[0].url, origin + "/api/preview-bootstrap");
  assert.equal(env.calls[0].options.credentials, "omit");
});

test("cold start stays locked on denial, a stale runtime, or an invalid session", async () => {
  for (const response of [
    {ok: false}, bootstrap({...tickets, revision: "b".repeat(40)}), bootstrap({...tickets, voice_session: ""}),
  ]) {
    let current = response;
    const env = setup(() => current);
    let opened = false;
    env.client.ready.then(() => { opened = true; });
    await settle();
    assert.equal(opened, false);
    assert.equal(env.app.hidden, true);
    assert.equal(env.retry.hidden, false);
    assert.equal(env.voice.content, "");
    current = bootstrap(tickets);
    await env.retry.click();
    await env.client.ready;
    assert.equal(opened, true);
    assert.equal(env.app.hidden, false);
  }
});

test("transport keeps media and workout actions on fixed Pi routes and omits browser credentials", async () => {
  const env = setup(() => bootstrap(tickets));
  await env.client.ready;
  await env.client.fetch("/camera/frame", {method: "POST", redirect: "follow", credentials: "include", mode: "no-cors"});
  await env.client.fetch("/voice/capture", {method: "POST"});
  await env.client.fetch("/voice/state");
  await env.client.fetch("/replay/assets/emily.mp4");
  await env.client.fetch("/replay/frame", {method: "POST"});
  await env.client.fetch("/finish", {method: "POST"});
  const accepted = env.calls.map(entry => entry.url);
  assert.deepEqual(accepted, [
    "/api/preview-bootstrap", "/camera/frame", "/voice/capture", "/voice/state", "/replay/assets/emily.mp4",
    "/replay/frame", "/finish",
  ].map(path => origin + path));
  for (const {options} of env.calls) {
    assert.equal(options.mode, "cors");
    assert.equal(options.credentials, "omit");
    assert.equal(options.redirect, "error");
    assert.equal(options.referrerPolicy, "no-referrer");
  }
  for (const route of [
    "https://other.example/camera/frame", "/camera/frame", "//other.example/", "/api/status?redirect=bad",
    "/replay/assets/unknown.mp4", "/replay/assets/../catalogue",
  ]) await assert.rejects(env.client.fetch(route), {name: "TypeError"});
  await assert.rejects(env.client.fetch("/api/status", {method: "POST"}), {name: "TypeError"});
  assert.equal(env.calls.length, accepted.length);
});

test("public session can retry capacity without a sign-in or private route", async () => {
  let response = {
    ok: false, status: 429,
    json: async () => ({message: "This connection has too many PT Plus sessions open."}),
    headers: new Map([["Retry-After", "18"]]),
  };
  const env = setup(() => response, {publicMode: true});
  await settle();
  assert.equal(env.app.hidden, true);
  assert.equal(env.retry.hidden, false);
  assert.match(env.status.textContent, /too many PT Plus sessions.*18 seconds/);
  assert.deepEqual(env.media, {stopped: 0, reloaded: 0});
  response = {...bootstrap(tickets), status: 201};
  await env.retry.click();
  await env.client.ready;
  assert.equal(env.app.hidden, false);
  assert.equal(env.voice.content, tickets.voice_session);
  assert.equal(env.replay.content, tickets.replay_session);
  assert.deepEqual(env.calls.map(({url, options}) => [url, options.method, options.body]),
    Array(2).fill(["/api/pt-plus/sessions", "POST", ""]));
  assert.equal(env.calls[1].options.credentials, "same-origin");
});

test("public app forwards only listed routes on the same origin", async () => {
  const env = setup(() => bootstrap(tickets), {publicMode: true});
  await env.client.ready;
  await env.client.fetch("/camera/frame", {
    method: "POST", credentials: "omit", mode: "cors", redirect: "follow", referrerPolicy: "no-referrer",
  });
  await env.client.fetch("/replay/frame", {method: "POST"});
  await env.client.fetch("/voice/capture", {method: "POST"});
  await env.client.fetch("/api/status");
  assert.deepEqual(env.calls.slice(1).map(entry => entry.url), [
    "/camera/frame", "/replay/frame", "/voice/capture", "/api/status",
  ].map(path => "/api/pt-plus" + path));
  for (const {options} of env.calls) {
    assert.equal(options.mode, "same-origin");
    assert.equal(options.credentials, "same-origin");
    assert.equal(options.redirect, "error");
    assert.equal(options.cache, "no-store");
    assert.equal(options.referrerPolicy, "same-origin");
  }
  for (const route of ["/api/preview-bootstrap", "/camera/frame?next=bad", "https://foreign.example/api/status"]) {
    await assert.rejects(env.client.fetch(route), {name: "TypeError"});
  }
  await assert.rejects(env.client.fetch("/sessions", {method: "POST"}), {name: "TypeError"});
  assert.equal(env.calls.length, 5);
});

test("public replay catalogue cannot forward an external media request to the gateway", async () => {
  const media = "https://upload.wikimedia.org/wikipedia/commons/a/aa/example.webm";
  const entries = {external: {path: media}};
  const env = setup(url => url.endsWith("/sessions") ? bootstrap(tickets) : bootstrap(entries), {publicMode: true});
  await env.client.ready;
  assert.deepEqual(await (await env.client.fetch("/replay/catalogue")).json(), entries);
  await assert.rejects(env.client.fetch(media), {name: "TypeError"});
  assert.equal(env.calls.length, 2);
  assert.equal(env.calls[1].url, "/api/pt-plus/replay/catalogue");
});

test("temporary failures leave Live open and confirmed expiry automatically reloads once", async () => {
  for (const code of [401, 410]) {
    const storage = new Map();
    let response = bootstrap(tickets);
    const env = setup(() => response, {publicMode: true, storage});
    await env.client.ready;
    response = {ok: false, status: 503};
    await env.client.fetch("/api/status");
    assert.equal(env.notice.hidden, false);
    assert.deepEqual(env.media, {stopped: 0, reloaded: 0});
    response = {ok: true, status: 200};
    await env.client.fetch("/api/status");
    assert.equal(env.notice.hidden, true);
    response = {ok: false, status: code};
    const results = await Promise.allSettled([
      env.client.fetch("/api/status"),
      env.client.fetch("/camera/frame", {method: "POST"}),
    ]);
    assert.ok(results.every(result => result.status === "rejected" && /session expired/.test(result.reason.message)));
    assert.equal(env.app.inert, true);
    assert.equal(env.events.filter(type => type === "pt-session-expired").length, 1);
    assert.equal(env.notice.hidden, true);
    assert.equal(storage.size, 0);
    await assert.rejects(env.client.fetch("/camera/open", {method: "POST"}), /session expired/);
    assert.deepEqual(env.media, {stopped: 1, reloaded: 1});
    assert.equal(env.calls.length, code === 401 ? 6 : 5);
  }
});

test("Replay expiry keeps its in-place recovery and does not reload", async () => {
  const renewed = {...tickets, voice_session: "d".repeat(32), replay_session: "e".repeat(32)};
  let response = bootstrap(tickets);
  const env = setup(() => response, {publicMode: true, replayActive: true});
  env.replay.content = tickets.replay_session;
  let recovered = 0;
  env.publicConnection.onReplayExpiry(() => { recovered++; });
  await env.client.ready;
  response = {ok: false, status: 410};
  await assert.rejects(env.client.fetch("/api/status"), /session expired/);
  assert.equal(recovered, 1);
  assert.equal(env.reload.hidden, false);
  assert.equal(env.app.inert, true);
  assert.match(env.noticeStatus.textContent, /Your selection and settings stay in this tab/);
  response = bootstrap(renewed);
  await env.reload.click();
  assert.equal(env.app.inert, false);
  assert.equal(env.reload.hidden, true);
  assert.equal(env.replay.content, renewed.replay_session);
  assert.equal(env.media.reloaded, 0);
});

test("network change reuses one authenticated workout and retries only rejected requests", async () => {
  const storage = new Map();
  let switched = false;
  let rebound = false;
  let resumed = 0;
  const env = setup(async (url, options) => {
    if (url.endsWith("/sessions")) {
      if (switched) {
        assert.equal(options.headers["X-Voice-Session"], tickets.voice_session);
        resumed++;
        await settle();
        rebound = true;
      }
      return bootstrap(tickets);
    }
    return rebound ? bootstrap({current_reps: 1}) : {ok: false, status: 401};
  }, {publicMode: true, storage});
  await env.client.ready;
  switched = true;
  const replies = await Promise.all([env.client.fetch("/api/status"), env.client.fetch("/camera/frame", {method: "POST"})]);
  assert.equal(resumed, 1);
  assert.equal((await replies[0].json()).current_reps, 1);
  assert.equal(replies[1].ok, true);
  assert.equal(env.calls.filter(row => row.url.endsWith("/camera/frame")).length, 2);
  assert.deepEqual(env.media, {stopped: 0, reloaded: 0});
  assert.equal(env.app.inert, undefined);
  assert.equal(env.notice.hidden, true);

  const reload = setup(() => bootstrap(tickets), {publicMode: true, storage});
  await reload.client.ready;
  assert.equal(reload.calls[0].options.headers["X-Voice-Session"], tickets.voice_session);
});

test("unknown outcome of a transport failure does not retry a workout action", async () => {
  const env = setup(url => {
    if (url.endsWith("/sessions")) return bootstrap(tickets);
    throw new Error("Network disconnected");
  }, {publicMode: true});
  await env.client.ready;
  await assert.rejects(env.client.fetch("/finish", {method: "POST"}), /Network disconnected/);
  assert.equal(env.calls.length, 2);
  assert.match(env.noticeStatus.textContent, /could not connect/);
  assert.equal(env.media.stopped, 0);
});

test("a second network change during retry keeps the session available", async () => {
  let settled = false;
  const storage = new Map();
  const env = setup(url => {
    if (url.endsWith("/sessions")) return bootstrap(tickets);
    return settled ? bootstrap({current_reps: 1}) : {ok: false, status: 401};
  }, {publicMode: true, storage});
  await env.client.ready;
  await assert.rejects(env.client.fetch("/api/status"), /could not connect/);
  assert.equal(env.media.stopped, 0);
  assert.equal(env.app.inert, undefined);
  assert.deepEqual([...storage.values()], [tickets.voice_session]);
  settled = true;
  assert.equal((await (await env.client.fetch("/api/status")).json()).current_reps, 1);
});


test("a rejected stored session informs the workout history before creating a new session", async () => {
  const storage = new Map();
  const first = setup(() => bootstrap(tickets), {publicMode: true, storage});
  await first.client.ready;
  let requests = 0;
  const next = setup(() => ++requests === 1 ? {ok: false, status: 401} : bootstrap(tickets),
    {publicMode: true, storage});
  await next.client.ready;
  assert.equal(requests, 2);
  assert.equal(next.events.filter(type => type === "pt-session-expired").length, 1);
});
