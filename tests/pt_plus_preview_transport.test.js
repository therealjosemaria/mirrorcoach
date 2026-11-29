const assert = require("node:assert/strict");
const fs = require("node:fs");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync("preview/pt-plus-live/preview-transport.js", "utf-8");
const origin = "https://workout-pi.example-tailnet.ts.net:18471";
const revision = "a".repeat(40);
const tickets = {voice_session: "b".repeat(32), replay_session: "c".repeat(32), revision};
const settle = () => new Promise(resolve => setImmediate(resolve));

function setup(respond) {
  const calls = [];
  const gate = {hidden: false};
  const status = {textContent: ""};
  const retry = {hidden: true, addEventListener(_type, fn) { this.click = fn; }};
  const app = {hidden: true};
  const voice = {content: ""};
  const replay = {content: ""};
  const document = {
    getElementById(id) { return {"preview-connect": gate, "preview-connection": status, "preview-retry": retry}[id]; },
    querySelector(selector) {
      return {"main[data-preview-app]": app, 'meta[name="voice-session"]': voice, 'meta[name="replay-session"]': replay}[selector];
    },
  };
  const window = {
    ptPlusPreviewConfig: {piOrigin: origin, revision},
    fetch(url, options) {
      calls.push({url, options});
      return respond();
    },
  };
  vm.runInNewContext(source, {window, document, AbortSignal});
  return {client: window.ptPlusPreview, calls, gate, status, retry, app, voice, replay};
}

const bootstrap = value => ({ok: true, json: async () => value});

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
