const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const script = fs.readFileSync(path.join(__dirname, "../apps/pt-plus-live/live-count.js"), "utf8");

function browser({webAudio = true, voices = [], failAudio = false, failSpeech = false, failCorrections = false, applePhone = false,
                  clock = performance, timer = {setTimeout, clearTimeout}, storage = undefined} = {}) {
  const status = {textContent: "", hidden: true};
  const caption = {textContent: "", hidden: true};
  const retry = {hidden: true, addEventListener(_, callback) { this.click = callback; }};
  const checks = {hidden: true, open: false};
  const calls = {assets: [], resumes: 0, sources: [], speech: [], cancelled: 0, media: [], revoked: []};
  let context;
  let media;
  const document = new EventTarget();
  const elements = {"live-audio-status": status, "live-audio-retry": retry, "live-audio-checks": checks,
    "live-coach-caption": caption};
  document.getElementById = id => elements[id];

  class MockAudioContext extends EventTarget {
    state = "suspended";
    canResume = true;
    constructor() {
      super();
      context = this;
    }
    resume() {
      calls.resumes++;
      if (!this.canResume) return Promise.reject(Error("Gesture required"));
      this.setState("running");
      return Promise.resolve();
    }
    setState(state) {
      this.state = state;
      this.dispatchEvent(new Event("statechange"));
    }
    decodeAudioData() { return Promise.resolve({duration: 125}); }
    createBufferSource() {
      if (failAudio) throw Error("Audio context interrupted");
      const source = {
        connect() {},
        disconnect() {},
        stop() { this.stopped = true; },
        start(...args) { this.args = args; },
        end() { this.onended(); },
      };
      calls.sources.push(source);
      return source;
    }
  }

  const urls = new Map();
  let nextURL = 0;
  class MockMedia {
    constructor() { media = this; }
    play() {
      this.ended = false;
      calls.media.push(urls.get(this.src));
      if (this.deferred) return new Promise(resolve => { this.resolvePlay = resolve; });
      return this.blocked ? Promise.reject(Error("Gesture required")) : Promise.resolve();
    }
    pause() { this.paused = true; }
    end() {
      this.ended = true;
      this.onended?.();
    }
  }

  const window = Object.assign(new EventTarget(), {
    sessionStorage: storage,
    AudioContext: webAudio ? MockAudioContext : undefined,
    navigator: {userAgent: applePhone ? "Mozilla/5.0 (iPhone)" : "Chromium"},
    Audio: MockMedia,
    OfflineAudioContext: class {
      constructor(channels, _, rate) {
        assert.equal(channels, 1);
        assert.equal(rate, 24000);
      }
      decodeAudioData() {
        const pcm = new Float32Array(125 * 24000);
        pcm[0] = .25;
        pcm[30000] = -.5;
        return Promise.resolve({duration: 125, getChannelData: () => pcm});
      }
    },
    fetch(url) {
      calls.assets.push(url);
      return Promise.resolve({ok: !(failCorrections && url.includes("coach-correction")), arrayBuffer: () => new ArrayBuffer(16)});
    },
    speechSynthesis: {
      getVoices() {
        if (failSpeech) throw Error("System speech unavailable");
        return voices;
      },
      speak(utterance) { calls.speech.push(utterance); utterance.onstart(); },
      cancel() { calls.cancelled++; },
    },
    SpeechSynthesisUtterance: class { constructor(text) { this.text = text; } },
  });
  vm.runInNewContext(script, {
    window, document, performance: clock, AbortSignal,
    setTimeout: timer.setTimeout, clearTimeout: timer.clearTimeout, Blob, URL: {
      createObjectURL(blob) {
        const url = "blob:test/" + nextURL++;
        urls.set(url, blob);
        return url;
      },
      revokeObjectURL(url) { calls.revoked.push(url); urls.delete(url); },
    },
  });
  return {player: window.ptLiveCount, calls, status, caption, retry, checks, document, window, context: () => context, media: () => media};
}

const settle = () => new Promise(resolve => setImmediate(resolve));

function fakeTime() {
  let now = 0, id = 0;
  const timers = new Map();
  return {
    clock: {now: () => now},
    timer: {
      setTimeout(fn, delay) { const token = ++id; timers.set(token, {fn, at: now + delay}); return token; },
      clearTimeout(token) { timers.delete(token); },
    },
    advance(ms) {
      const end = now + ms;
      for (;;) {
        const first = [...timers].sort((a, b) => a[1].at - b[1].at)[0];
        if (!first || first[1].at > end) break;
        timers.delete(first[0]);
        now = first[1].at;
        first[1].fn();
      }
      now = end;
    },
  };
}

test("each correction repeats only after three more confirmed reps, independently", async () => {
  const {player, calls} = browser();
  player.start(); player.cameraReady(); await settle();
  const stance = "Place your feet about shoulder-width apart.";
  const hip = "As you lower, move your hips back.";
  player.correction(stance);
  assert.equal(calls.sources.length, 1);
  calls.sources[0].end();
  player.observeReps(2); player.correction(stance);
  assert.equal(calls.sources.length, 1);
  player.correction(hip);
  assert.equal(calls.sources.length, 2, "another component remains eligible");
  calls.sources[1].end();
  player.observeReps(3); player.correction(stance);
  assert.equal(calls.sources.length, 3);
  calls.sources[2].end();
  player.pause();
});

test("camera reconnect retains cue history; a new workout clears it", async () => {
  const {player, calls} = browser();
  const cue = "As you squat, lift your chest and keep it facing forward.";
  player.start(); player.cameraReady(); await settle();
  player.observeReps(3); player.correction(cue); calls.sources[0].end();
  player.pause(); player.reset(3, false, 3); player.start(); player.cameraReady(); await settle();
  player.observeReps(5); player.correction(cue);
  assert.equal(calls.sources.length, 1);
  player.observeReps(6); player.correction(cue);
  assert.equal(calls.sources.length, 2);
  calls.sources[1].end();
  player.reset(0, true, 0); player.start(); player.cameraReady(); await settle();
  player.correction(cue);
  assert.equal(calls.sources.length, 3);
  player.pause();
});

test("blocked iPhone playback does not start the three-rep reminder gap", async () => {
  const {player, calls, media} = browser({applePhone: true});
  const cue = "As you lower, move your hips back.";
  player.start(); media().end(); player.cameraReady(); await settle();
  media().blocked = true; player.correction(cue); await settle();
  media().blocked = false; player.correction(cue); await settle();
  assert.equal(calls.media.length, 3, "the correction is retried at the same rep");
  media().end(); player.pause();
});

test("a resolved issue can be corrected immediately if it recurs; persistent recurrence waits", async () => {
  for (const [component, cue] of Object.entries({
    stance: "Place your feet about shoulder-width apart.",
    hips: "As you lower, move your hips back.",
    torso: "As you squat, lift your chest and keep it facing forward.",
  })) {
    const time = fakeTime();
    const {player, calls} = browser(time);
    player.start(); player.cameraReady(); await settle();
    player.observeReps(1);
    player.observeCorrectionEvidence({[component]: "warranted"});
    player.correction(cue);
    assert.equal(calls.sources.length, 1, `${component}: initial cue plays`);
    calls.sources[0].end();
    time.advance(5001);
    player.observeReps(2);
    player.observeCorrectionEvidence({[component]: "cleared"});
    player.observeCorrectionEvidence({[component]: "cleared"});
    player.correction(cue);
    assert.equal(calls.sources.length, 1, `${component}: resolved correction stays quiet`);
    player.observeCorrectionEvidence({[component]: "warranted"});
    player.correction(cue);
    assert.equal(calls.sources.length, 1, `${component}: no repeat in the clearance rep`);
    player.observeReps(3); player.observeCorrectionEvidence({[component]: "warranted"});
    player.correction(cue);
    assert.equal(calls.sources.length, 2, `${component}: fresh recurrence plays in the next rep`);
    calls.sources[1].end();
    time.advance(5001);
    player.observeReps(5);
    player.correction(cue);
    assert.equal(calls.sources.length, 2, `${component}: persistent issue waits three reps`);
    player.observeReps(6);
    player.correction(cue);
    assert.equal(calls.sources.length, 3, `${component}: persistent reminder at three reps`);
    player.pause();
  }
});

test("third queued correction is cancelled when its evidence clears during the five-second wait", async () => {
  const time = fakeTime();
  const {player, calls} = browser(time);
  player.start(); player.cameraReady(); await settle();
  player.correction("Place your feet about shoulder-width apart.");
  player.correction("As you lower, move your hips back.");
  player.correction("As you squat, lift your chest and keep it facing forward.");
  calls.sources[0].end();
  calls.sources[1].end();
  calls.sources[2].end();
  player.observeCorrectionEvidence({torso: "cleared"});
  time.advance(5001);
  assert.equal(calls.sources.length, 3, "resolved third correction and its transition stay silent");
  player.pause();
});

test("three supported corrections play in order with Also and a five-second third-cue gap", async () => {
  const time = fakeTime();
  const {player, calls, caption} = browser(time);
  player.start(); player.cameraReady(); await settle();
  player.correction("Place your feet about shoulder-width apart.");
  player.correction("As you lower, move your hips back.");
  player.correction("As you squat, lift your chest and keep it facing forward.");
  assert.equal(calls.sources.length, 1);
  calls.sources[0].end();
  assert.equal(caption.textContent, "Also…");
  assert.equal(calls.sources.length, 2, "second cue begins with Also");
  calls.sources[1].end();
  assert.equal(caption.textContent, "As you lower, move your hips back.");
  calls.sources[2].end();
  time.advance(4999);
  assert.equal(calls.sources.length, 3, "third cue waits");
  time.advance(1);
  assert.equal(calls.sources.length, 4);
  assert.equal(caption.textContent, "Also…");
  calls.sources[3].end();
  assert.equal(caption.textContent, "As you squat, lift your chest and keep it facing forward.");
  calls.sources[4].end();
  player.pause();
});

test("unknown view keeps a queued cue; explicit clearance cancels it", async () => {
  const {player, calls} = browser();
  player.start(); player.cameraReady(); await settle();
  player.correction("Place your feet about shoulder-width apart.");
  player.correction("As you lower, move your hips back.");
  player.observeCorrectionEvidence({hips: "unknown"});
  assert.equal(calls.sources.length, 1);
  player.observeCorrectionEvidence({hips: "cleared"});
  calls.sources[0].end();
  assert.equal(calls.sources.length, 1, "cleared hip cue is not played");
  player.pause();
});

test("an issue cleared during Also does not speak the no-longer-needed cue", async () => {
  const {player, calls} = browser();
  player.start(); player.cameraReady(); await settle();
  player.correction("Place your feet about shoulder-width apart.");
  player.correction("As you lower, move your hips back.");
  calls.sources[0].end();
  assert.equal(calls.sources.length, 2, "Also started");
  player.observeCorrectionEvidence({hips: "cleared"});
  calls.sources[1].end();
  assert.equal(calls.sources.length, 2, "the cleared correction never starts");
  player.pause();
});

test("the iPhone queue plays Also before follow-ups and preserves the delayed third", async () => {
  const time = fakeTime();
  const {player, calls, caption, media} = browser({...time, applePhone: true});
  player.start(); media().end(); player.cameraReady(); await settle();
  player.correction("Place your feet about shoulder-width apart."); await settle();
  player.correction("As you lower, move your hips back.");
  player.correction("As you squat, lift your chest and keep it facing forward.");
  media().end(); await settle();
  assert.equal(caption.textContent, "Also…");
  media().end(); await settle();
  assert.equal(caption.textContent, "As you lower, move your hips back.");
  media().end();
  time.advance(4999);
  assert.equal(calls.media.length, 4, "third waits after second correction");
  time.advance(1); await settle();
  assert.equal(caption.textContent, "Also…");
  media().end(); await settle();
  assert.equal(caption.textContent, "As you squat, lift your chest and keep it facing forward.");
  media().end(); player.pause();
});

test("a late iPhone playback resolution after pause cannot record a reminder", async () => {
  const {player, calls, media} = browser({applePhone: true});
  const cue = "As you squat, lift your chest and keep it facing forward.";
  player.start(); media().end(); player.cameraReady(); await settle();
  media().deferred = true;
  player.correction(cue);
  const resolveOld = media().resolvePlay;
  player.pause();
  media().deferred = false;
  resolveOld(); await settle();
  player.reset(0, false, 0); player.start(); media().end(); player.cameraReady(); await settle();
  player.correction(cue); await settle();
  assert.equal(calls.media.length, 4, "stale callback did not suppress a fresh cue");
  media().end(); player.pause();
});

test("clearing a correction before iPhone playback resolves stops it and permits a fresh cue", async () => {
  const {player, calls, caption, media} = browser({applePhone: true});
  const cue = "As you squat, lift your chest and keep it facing forward.";
  player.start(); media().end(); player.cameraReady(); await settle();
  media().deferred = true;
  player.correction(cue);
  const resolveOld = media().resolvePlay;
  player.observeCorrectionEvidence({torso: "cleared"});
  assert.equal(media().paused, true);
  resolveOld(); await settle();
  assert.equal(caption.hidden, true, "late audio promise cannot revive the cleared cue");
  player.observeCorrectionEvidence({torso: "warranted"});
  media().deferred = false;
  player.correction(cue); await settle();
  assert.equal(calls.media.length, 3, "cleared unplayed cue did not start cooldown");
  assert.equal(caption.textContent, cue);
  media().end(); player.pause();
});

test("a third correction arriving after the second ends still waits five seconds", async () => {
  const time = fakeTime();
  const {player, calls, caption} = browser(time);
  player.start(); player.cameraReady(); await settle();
  player.correction("Place your feet about shoulder-width apart.");
  player.correction("As you lower, move your hips back.");
  calls.sources[0].end(); calls.sources[1].end(); calls.sources[2].end();
  time.advance(100);
  player.correction("As you squat, lift your chest and keep it facing forward.");
  assert.equal(calls.sources.length, 3);
  time.advance(4899);
  assert.equal(calls.sources.length, 3);
  time.advance(1);
  assert.equal(calls.sources.length, 4);
  assert.equal(caption.textContent, "Also…");
  calls.sources[3].end(); calls.sources[4].end(); player.pause();
});

test("a follow-up arriving shortly after the first ends begins with Also", async () => {
  const time = fakeTime();
  const {player, calls, caption} = browser(time);
  player.start(); player.cameraReady(); await settle();
  player.correction("Place your feet about shoulder-width apart.");
  calls.sources[0].end();
  time.advance(100);
  player.correction("As you lower, move your hips back.");
  assert.equal(caption.textContent, "Also…");
  calls.sources[1].end();
  assert.equal(caption.textContent, "As you lower, move your hips back.");
  calls.sources[2].end(); player.pause();
});

test("a follow-up well after the first cue starts a separate sequence", async () => {
  const time = fakeTime();
  const {player, calls, caption} = browser(time);
  player.start(); player.cameraReady(); await settle();
  player.correction("Place your feet about shoulder-width apart.");
  calls.sources[0].end();
  time.advance(5001);
  player.correction("As you lower, move your hips back.");
  assert.equal(caption.textContent, "As you lower, move your hips back.");
  assert.equal(calls.sources.length, 2, "no unnecessary Also prefix");
  calls.sources[1].end(); player.pause();
});

test("expired sequence resets when a new cue interrupts a count", async () => {
  const time = fakeTime();
  const {player, calls, caption} = browser(time);
  player.start(); player.cameraReady(); await settle();
  player.correction("Place your feet about shoulder-width apart.");
  player.correction("As you lower, move your hips back.");
  calls.sources[0].end(); calls.sources[1].end(); calls.sources[2].end();
  time.advance(15001);
  player.count(1);
  player.correction("As you squat, lift your chest and keep it facing forward.");
  assert.equal(calls.sources[3].stopped, true);
  assert.equal(caption.textContent, "As you squat, lift your chest and keep it facing forward.");
  assert.equal(calls.sources.length, 5, "expired sequence does not add Also");
  calls.sources[4].end(); player.pause();
});

test("missing Michael clips show an unspoken correction and clear it on stop", async () => {
  const {player, calls, caption, status} = browser({failCorrections: true});
  player.start();
  player.cameraReady();
  await settle();
  player.correction("As you squat, lift your chest and keep it facing forward.");
  assert.equal(calls.speech.length, 0);
  assert.equal(caption.textContent, "As you squat, lift your chest and keep it facing forward.");
  assert.equal(caption.hidden, false);
  assert.match(status.textContent, /voice unavailable/i);
  player.pause();
  assert.equal(caption.hidden, true);
});

test("an unsupported correction stays visible without inventing different speech", async () => {
  const {player, calls, caption, status} = browser({failSpeech: true});
  player.start();
  player.cameraReady();
  await settle();
  player.correction("Move your hips back.");
  assert.equal(caption.textContent, "Move your hips back.");
  assert.equal(calls.speech.length, 0);
  assert.match(status.textContent, /voice unavailable/i);
  player.pause();
});

test("failed audio source displays the unsaid correction as text", async () => {
  const {player, caption, status} = browser({failAudio: true});
  player.start();
  player.cameraReady();
  await settle();
  player.correction("As you squat, lift your chest and keep it facing forward.");
  assert.equal(caption.textContent, "As you squat, lift your chest and keep it facing forward.");
  assert.equal(caption.hidden, false);
  assert.match(status.textContent, /voice unavailable/i);
  player.pause();
});

test("Michael's correction continues when a count arrives and repeated cues are suppressed", async () => {
  const {player, calls, caption} = browser();
  player.start();
  player.cameraReady();
  await settle();
  player.correction("As you squat, lift your chest and keep it facing forward.");
  assert.equal(calls.sources.length, 1);
  assert.equal(caption.textContent, "As you squat, lift your chest and keep it facing forward.");
  assert.equal(caption.hidden, false);
  player.correction("As you squat, lift your chest and keep it facing forward.");
  assert.equal(calls.sources.length, 1);
  player.count(1);
  assert.equal(calls.sources[0].stopped, undefined);
  assert.equal(caption.hidden, false);
  assert.equal(calls.sources.length, 1);
  calls.sources[0].end();
  assert.equal(caption.hidden, true);
  assert.equal(calls.sources.length, 2);
  assert.equal(calls.sources[1].args[1], 0);
  calls.sources[1].end();
  player.pause();
});

test("a fresh correction interrupts a spoken count immediately", async () => {
  const {player, calls, caption} = browser();
  player.start();
  player.cameraReady();
  await settle();
  player.count(1);
  assert.equal(calls.sources.length, 1);
  player.correction("As you squat, lift your chest and keep it facing forward.");
  assert.equal(calls.sources[0].stopped, true);
  assert.equal(calls.sources.length, 2);
  assert.equal(caption.textContent, "As you squat, lift your chest and keep it facing forward.");
  calls.sources[0].end(); // Late onended callback must not stop the correction.
  assert.equal(caption.hidden, false);
  calls.sources[1].end();
  assert.equal(calls.sources.length, 2, "the interrupted count is not replayed late");
  player.pause();
});

test("a count that becomes stale during a correction is not spoken later", async () => {
  let now = 0;
  const {player, calls} = browser({clock: {now: () => now}});
  player.start();
  player.cameraReady();
  await settle();
  player.correction("As you squat, lift your chest and keep it facing forward.");
  player.count(1);
  now = 1501;
  calls.sources[0].end();
  assert.equal(calls.sources.length, 1);
  player.count(2);
  assert.equal(calls.sources.length, 2);
  assert.equal(calls.sources[1].args[1], 1.25);
  player.pause();
});

test("a stopped camera discards a queued correction and later sessions can speak", async () => {
  const {player, calls} = browser();
  player.start();
  player.cameraReady();
  await settle();
  player.count(1);
  player.correction("Place your feet about shoulder-width apart.");
  assert.equal(calls.speech.length, 0);
  player.pause();
  assert.equal(calls.speech.length, 0);
  player.reset();
  player.start();
  player.cameraReady();
  await settle();
  player.correction("Place your feet about shoulder-width apart.");
  assert.equal(calls.sources.length, 3);
  player.pause();
});

test("a correction waiting behind another correction expires without speech or caption", async () => {
  let now = 0;
  const {player, calls, caption} = browser({
    voices: [{localService: true, lang: "en-US"}], clock: {now: () => now},
  });
  player.start();
  player.cameraReady();
  await settle();
  player.correction("As you squat, lift your chest and keep it facing forward.");
  player.correction("As you lower, move your hips back.");
  now = 15001;
  calls.sources[0].end();
  assert.equal(calls.speech.length, 0);
  assert.equal(caption.hidden, true);
  assert.equal(calls.sources.length, 1);
  player.pause();
});

test("mocked Web Audio activates on the gesture and plays confirmed sprite slots only once", async () => {
  const {player, calls} = browser();
  assert.deepEqual(calls.assets, ["/squat-counts.mp3", "/coach-correction-stance.mp3", "/coach-correction-hip.mp3", "/coach-correction-torso.mp3", "/coach-transition-also.mp3"]);
  player.count(0);
  player.start();
  assert.equal(calls.resumes, 1);
  await settle();

  player.count(1);
  player.count(1);
  player.count("2");
  player.count(2);
  assert.deepEqual(calls.sources.map(source => source.args), [[0, 0, 1.25]]);
  calls.sources[0].end();
  assert.deepEqual(calls.sources.map(source => source.args), [[0, 0, 1.25], [0, 1.25, 1.25]]);
  calls.sources[1].end();

  player.count(2);
  assert.equal(calls.sources.length, 2);
  assert.equal(calls.assets.length, 5, "no per-count requests");
  assert.equal(calls.speech.length, 0);
});

test("pause drops the pending clip and late callbacks while preserving the current count", async () => {
  const {player, calls} = browser();
  player.start();
  await settle();

  player.count(8);
  player.count(9);
  player.count(10);
  player.pause();
  assert.equal(calls.sources[0].stopped, true);
  calls.sources[0].end();
  player.count(10);
  assert.equal(calls.sources.length, 1);
  player.count(11);
  assert.deepEqual(calls.sources[1].args, [0, 12.5, 1.25]);
  calls.sources[1].end();

  player.reset(4);
  player.count(4);
  assert.equal(calls.sources.length, 2);
  player.count(5);
  assert.deepEqual(calls.sources[2].args, [0, 5, 1.25]);
  calls.sources[2].end();
});

test("fallback uses an English local voice for counts beyond the sprite and clears it on pause", async () => {
  const local = {localService: true, lang: "en-US"};
  const {player, calls, status} = browser({
    voices: [{localService: false, lang: "en-GB"}, local],
  });
  player.start();
  await settle();

  player.count(101);
  assert.equal(calls.sources.length, 0);
  assert.equal(calls.speech[0].text, "101");
  assert.equal(calls.speech[0].voice, local);
  assert.equal(status.hidden, true);
  player.count(102);
  player.pause();
  assert.equal(calls.cancelled, 1);
  assert.equal(calls.speech.length, 1);
  calls.speech[0].onend();
  player.count(103);
  assert.equal(calls.speech[1].text, "103");
  calls.speech[1].onend();
});

test("audio failure exposes retry without accepting a remote voice or replaying an old count", () => {
  const voices = [{localService: false, lang: "en-US"}];
  const {player, calls, status, retry} = browser({webAudio: false, voices});
  player.start();
  player.count(1);
  assert.equal(calls.speech.length, 0);
  assert.match(status.textContent, /on-screen count can continue/);
  assert.equal(retry.hidden, false);

  voices.push({localService: true, lang: "en-AU"});
  retry.click();
  player.count(2);
  assert.equal(calls.speech.length, 1);
  assert.equal(calls.speech[0].text, "2");
  assert.equal(status.hidden, true);
  assert.equal(retry.hidden, true);
  calls.speech[0].onend();
});

test("audio errors never propagate to live camera processing", async () => {
  const {player, status, retry} = browser({failAudio: true, failSpeech: true});
  player.start();
  await settle();
  assert.doesNotThrow(() => player.count(1));
  assert.match(status.textContent, /on-screen count can continue/);
  assert.equal(retry.hidden, false);
});

test("camera permission interruption is recovered before the first confirmed rep", async () => {
  const {player, calls, context, retry} = browser();
  player.start();
  await settle();
  context().setState("interrupted");
  player.cameraReady();
  await settle();

  assert.equal(calls.resumes, 2);
  assert.equal(retry.hidden, true);
  player.count(1);
  assert.deepEqual(calls.sources.map(source => source.args), [[0, 0, 1.25]]);
  calls.sources[0].end();
});

test("a foreground gesture can recover blocked speech without replaying interrupted or stopped clips", async () => {
  const {player, calls, context, retry, document} = browser();
  player.start();
  player.cameraReady();
  await settle();
  player.count(1);

  context().canResume = false;
  context().setState("interrupted");
  assert.equal(calls.sources[0].stopped, true);
  assert.equal(retry.hidden, false);
  document.visibilityState = "visible";
  document.dispatchEvent(new Event("visibilitychange"));
  await settle();
  assert.equal(calls.resumes, 2);
  assert.equal(retry.hidden, false);

  context().canResume = true;
  retry.click();
  await settle();
  assert.equal(retry.hidden, true);
  player.count(1);
  player.count(2);
  assert.deepEqual(calls.sources.map(source => source.args), [[0, 0, 1.25], [0, 1.25, 1.25]]);
  player.pause();
  assert.equal(calls.sources[1].stopped, true);
  context().setState("interrupted");
  document.dispatchEvent(new Event("visibilitychange"));
  assert.equal(calls.resumes, 3);
});

test("iPhone primes one media element and plays separate WAVs from the existing sprite", async () => {
  const {player, calls, retry, checks, media} = browser({applePhone: true});
  player.start();
  assert.equal(calls.media.length, 1, "play is invoked synchronously in the start gesture");
  assert.equal(calls.resumes, 0, "iPhone uses the media pipeline with offline decoding");
  const warmup = new Uint8Array(await calls.media[0].arrayBuffer());
  assert.ok(warmup.subarray(44).every(value => value === 0));
  media().end();
  player.cameraReady();
  await settle();
  assert.equal(retry.hidden, false);
  assert.equal(checks.hidden, false);
  assert.equal(checks.open, false);

  player.count(1);
  player.count(1);
  media().end();
  player.count(2);
  assert.equal(calls.media.length, 3);
  const numbers = await Promise.all(calls.media.slice(1).map(async blob => {
    assert.equal(blob.type, "audio/wav");
    const wav = new DataView(await blob.arrayBuffer());
    assert.equal(wav.getUint32(0), 0x52494646);
    assert.equal(wav.getUint32(24, true), 24000);
    assert.equal(wav.getUint32(40, true), 60000);
    return wav.getInt16(44, true);
  }));
  assert.deepEqual(numbers, [8192, -16384]);
  checks.open = true;
  player.pause();
  assert.equal(media().paused, true);
  assert.equal(calls.revoked.length, 3);
  assert.equal(retry.hidden, true);
  assert.equal(checks.hidden, true);
  assert.equal(checks.open, false);
  assert.equal(calls.assets.length, 5);
});

test("iPhone autoplay failure leaves an optional sound test without repeating a count", async () => {
  const {player, calls, status, retry, media} = browser({applePhone: true});
  player.start();
  await settle();
  media().end();
  player.cameraReady();
  media().blocked = true;
  player.count(1);
  await settle();
  assert.match(status.textContent, /Tap Test count audio/);

  media().blocked = false;
  retry.click();
  await settle();
  assert.match(status.textContent, /Sound test started/);
  media().end();
  player.count(1);
  assert.equal(calls.media.length, 3, "the sound test does not replay count one");
  player.count(2);
  assert.equal(calls.media.length, 4);
  media().end();
});

test("iPhone plays each Michael correction through the primed element with matching captions", async () => {
  const time = fakeTime();
  const {player, calls, caption, media} = browser({...time, applePhone: true});
  const phrases = ["Place your feet about shoulder-width apart.",
    "As you lower, move your hips back.", "As you squat, lift your chest and keep it facing forward."];
  player.start();
  media().end();
  player.cameraReady();
  await settle();
  for (const text of phrases) {
    player.correction(text);
    await settle();
    assert.equal(calls.media.at(-1).type, "audio/mpeg");
    assert.equal(caption.textContent, text);
    assert.equal(caption.hidden, false);
    media().end();
    assert.equal(caption.hidden, true);
    time.advance(15001); // Treat the next cue as a separate conversation.
  }
  assert.equal(calls.speech.length, 0);
  assert.equal(calls.revoked.length, 4);
  player.pause();
});

test("iPhone count waits for correction, preserving its caption and audio URL", async () => {
  const {player, calls, caption, media} = browser({applePhone: true});
  player.start();
  media().end();
  player.cameraReady();
  await settle();
  player.correction("As you squat, lift your chest and keep it facing forward.");
  await settle();
  assert.equal(caption.hidden, false);
  player.count(1);
  assert.equal(caption.hidden, false);
  assert.equal(calls.media.at(-1).type, "audio/mpeg");
  assert.equal(calls.revoked.length, 1);
  media().end();
  assert.equal(caption.hidden, true);
  assert.equal(calls.media.at(-1).type, "audio/wav");
  assert.equal(calls.revoked.length, 2);
  media().end();
  player.pause();
});

test("iPhone correction preempts a count without overlapping audio", async () => {
  const {player, calls, caption, media} = browser({applePhone: true});
  player.start();
  media().end();
  player.cameraReady();
  await settle();
  player.count(1);
  assert.equal(calls.media.at(-1).type, "audio/wav");
  player.correction("As you squat, lift your chest and keep it facing forward.");
  await settle();
  assert.equal(calls.media.at(-1).type, "audio/mpeg");
  assert.equal(calls.revoked.length, 2, "priming and interrupted count URLs released");
  assert.equal(caption.textContent, "As you squat, lift your chest and keep it facing forward.");
  media().end();
  assert.equal(calls.media.length, 3, "interrupted count does not replay");
  player.pause();
});

test("iPhone denied correction audio shows text and no system voice", async () => {
  const {player, calls, caption, status, media} = browser({applePhone: true});
  player.start();
  media().end();
  player.cameraReady();
  await settle();
  media().blocked = true;
  player.correction("As you lower, move your hips back.");
  await settle();
  assert.equal(caption.textContent, "As you lower, move your hips back.");
  assert.equal(caption.hidden, false);
  assert.match(status.textContent, /voice unavailable/i);
  assert.equal(calls.speech.length, 0);
  player.pause();
});

function testStorage() {
  const values = new Map();
  return {
    getItem: key => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, String(value)),
    removeItem: key => values.delete(key),
  };
}

test("resolution clears only its own reminder history and survives a same-workout reload", async () => {
  const storage = testStorage();
  const id = "11111111-1111-4111-8111-111111111111";
  const key = "pt-plus-correction-history-v1";
  storage.setItem(key, JSON.stringify({workoutId: id, components: {stance: 1, hips: 1, torso: 1}}));
  const first = browser({storage});
  first.player.reset(2, false, 2, id);
  first.player.start(); first.player.cameraReady(); await settle();
  first.player.observeCorrectionEvidence({stance: "cleared"});
  first.player.observeCorrectionEvidence({stance: "cleared"});
  assert.deepEqual(JSON.parse(storage.getItem(key)), {workoutId: id, components: {stance: 1, hips: 1, torso: 1}, resolved: {stance: 2}});
  first.player.observeCorrectionEvidence({stance: "unknown"});
  first.player.correction("Place your feet about shoulder-width apart.");
  assert.equal(first.calls.sources.length, 0, "unknown cannot resurrect a cleared candidate");
  first.player.pause();

  const resumed = browser({storage});
  resumed.player.reset(2, false, 2, id);
  resumed.player.start(); resumed.player.cameraReady(); await settle();
  resumed.player.observeReps(3);
  resumed.player.observeCorrectionEvidence({stance: "warranted", hips: "unknown"});
  resumed.player.correction("Place your feet about shoulder-width apart.");
  assert.equal(resumed.calls.sources.length, 1, "a fresh recurrence is immediately eligible after reload");
  resumed.calls.sources[0].end();
  resumed.player.observeCorrectionEvidence({stance: "unknown", hips: "unknown"});
  resumed.player.correction("As you lower, move your hips back.");
  resumed.player.correction("Place your feet about shoulder-width apart.");
  assert.equal(resumed.calls.sources.length, 1, "unknown does not clear either cooldown");
  assert.deepEqual(JSON.parse(storage.getItem(key)), {workoutId: id, components: {stance: 3, hips: 1, torso: 1}});
  resumed.player.pause();
});

test("cleared evidence cancels an unstarted iPhone recurrence without reviving its history", async () => {
  const storage = testStorage(), time = fakeTime();
  const id = "11111111-1111-4111-8111-111111111111";
  const key = "pt-plus-correction-history-v1";
  const cue = "As you squat, lift your chest and keep it facing forward.";
  const {player, media, calls, caption} = browser({...time, storage, applePhone: true});
  player.reset(0, true, 0, id);
  player.start(); media().end(); player.cameraReady(); await settle();
  player.observeReps(1); player.observeCorrectionEvidence({torso: "warranted"});
  player.correction(cue); await settle(); media().end(); time.advance(5001);
  player.observeReps(2); player.observeCorrectionEvidence({torso: "cleared"});
  assert.deepEqual(JSON.parse(storage.getItem(key)), {workoutId: id, components: {torso: 1}, resolved: {torso: 2}});
  player.observeReps(3); player.observeCorrectionEvidence({torso: "warranted"});
  media().deferred = true; player.correction(cue);
  const resolveOld = media().resolvePlay;
  player.observeCorrectionEvidence({torso: "cleared"});
  resolveOld(); await settle();
  assert.equal(caption.hidden, true);
  assert.deepEqual(JSON.parse(storage.getItem(key)), {workoutId: id, components: {torso: 1}, resolved: {torso: 3}});
  player.observeReps(4); player.observeCorrectionEvidence({torso: "warranted"});
  media().deferred = false; player.correction(cue); await settle();
  assert.equal(calls.media.length, 4, "fresh warranted cue can still play");
  assert.deepEqual(JSON.parse(storage.getItem(key)), {workoutId: id, components: {torso: 4}});
  media().end(); player.pause();
});

test("a fresh browser instance restores only the matching workout's played correction history", async () => {
  const storage = testStorage();
  const id = "11111111-1111-4111-8111-111111111111";
  const key = "pt-plus-correction-history-v1";
  const cue = "As you squat, lift your chest and keep it facing forward.";
  const first = browser({storage});
  first.player.reset(0, true, 0, id);
  first.player.start(); first.player.cameraReady(); await settle();
  first.player.observeReps(3); first.player.correction(cue);
  assert.deepEqual(JSON.parse(storage.getItem(key)), {workoutId: id, components: {torso: 3}});
  first.player.pause();

  const resumed = browser({storage});
  resumed.player.reset(4, false, 4, id);
  resumed.player.start(); resumed.player.cameraReady(); await settle();
  resumed.player.correction(cue);
  resumed.player.observeReps(5); resumed.player.correction(cue);
  assert.equal(resumed.calls.sources.length, 0);
  resumed.player.observeReps(6); resumed.player.correction(cue);
  assert.equal(resumed.calls.sources.length, 1);
  assert.deepEqual(JSON.parse(storage.getItem(key)), {workoutId: id, components: {torso: 6}});
  resumed.player.pause();
});

test("a different workout, malformed history, and expiry cannot retain an old cooldown", async () => {
  const storage = testStorage();
  const key = "pt-plus-correction-history-v1";
  const firstId = "11111111-1111-4111-8111-111111111111";
  const secondId = "22222222-2222-4222-8222-222222222222";
  const cue = "Place your feet about shoulder-width apart.";
  storage.setItem(key, JSON.stringify({workoutId: firstId, components: {stance: 1}}));
  const other = browser({storage});
  other.player.reset(1, false, 1, secondId);
  assert.equal(storage.getItem(key), null);
  other.player.start(); other.player.cameraReady(); await settle();
  other.player.correction(cue);
  assert.equal(other.calls.sources.length, 1);
  other.window.dispatchEvent(new Event("pt-session-expired"));
  assert.equal(storage.getItem(key), null);
  other.player.reset(0, true, 0, firstId);
  other.player.start(); other.player.cameraReady(); await settle();
  other.player.correction(cue);
  assert.equal(other.calls.sources.length, 2);
  other.player.pause();

  storage.setItem(key, JSON.stringify({workoutId: firstId, components: {stance: 999, token: "secret"}}));
  const invalid = browser({storage});
  invalid.player.reset(1, false, 1, firstId);
  assert.equal(storage.getItem(key), null);
  invalid.player.start(); invalid.player.cameraReady(); await settle();
  invalid.player.correction(cue);
  assert.equal(invalid.calls.sources.length, 1);
  invalid.player.pause();
});

test("blocked browser storage does not block coaching or leave delayed expiry playback alive", async () => {
  const storage = {getItem() { throw Error("blocked"); }, setItem() { throw Error("blocked"); },
    removeItem() { throw Error("blocked"); }};
  const env = browser({storage, applePhone: true});
  env.player.reset(0, true, 0, "11111111-1111-4111-8111-111111111111");
  env.player.start(); env.player.cameraReady(); await settle();
  env.media().deferred = true;
  env.player.correction("As you lower, move your hips back.");
  env.window.dispatchEvent(new Event("pt-session-expired"));
  env.media().resolvePlay(); await settle();
  assert.equal(env.caption.hidden, true);
  env.player.pause();
});

test("failed audio never persists a reminder and reload retains each component independently", async () => {
  const storage = testStorage();
  const id = "11111111-1111-4111-8111-111111111111";
  const key = "pt-plus-correction-history-v1";
  const failed = browser({storage, failAudio: true});
  failed.player.reset(0, true, 0, id);
  failed.player.start(); failed.player.cameraReady(); await settle();
  failed.player.correction("As you lower, move your hips back.");
  assert.equal(storage.getItem(key), null);
  storage.setItem(key, JSON.stringify({workoutId: id, components: {stance: 1, hips: 2, torso: 3}}));
  const resumed = browser({storage});
  resumed.player.reset(3, false, 3, id);
  resumed.player.start(); resumed.player.cameraReady(); await settle();
  for (const text of ["Place your feet about shoulder-width apart.", "As you lower, move your hips back.", "As you squat, lift your chest and keep it facing forward."]) {
    resumed.player.correction(text);
  }
  assert.equal(resumed.calls.sources.length, 0);
  resumed.player.observeReps(4);
  resumed.player.correction("Place your feet about shoulder-width apart.");
  assert.equal(resumed.calls.sources.length, 1);
  assert.deepEqual(JSON.parse(storage.getItem(key)), {workoutId: id, components: {stance: 4, hips: 2, torso: 3}});
  resumed.player.pause();
});

test('same-rep clearance jitter cannot repeat a spoken correction or carry stale evidence', async () => {
  for (const [component, cue] of Object.entries({
    stance: 'Place your feet about shoulder-width apart.',
    hips: 'As you lower, move your hips back.',
    torso: 'As you squat, lift your chest and keep it facing forward.',
  })) {
    const time = fakeTime();
    const {player, calls} = browser(time);
    player.start(); player.cameraReady(); await settle();
    player.observeReps(2);
    player.observeCorrectionEvidence({[component]: 'warranted'});
    player.correction(cue);
    assert.equal(calls.sources.length, 1);
    calls.sources[0].end(); time.advance(5001);
    player.observeCorrectionEvidence({[component]: 'cleared'});
    player.observeCorrectionEvidence({[component]: 'warranted'});
    player.correction(cue);
    assert.equal(calls.sources.length, 1, component + ': no repeat in same rep');
    player.observeReps(3);
    player.correction(cue);
    assert.equal(calls.sources.length, 1, component + ': old evidence cannot carry to next rep');
    player.observeCorrectionEvidence({[component]: 'warranted'});
    player.correction(cue);
    assert.equal(calls.sources.length, 2, component + ': fresh recurrence on later rep is spoken');
    player.pause();
  }
});

test('an unspoken queued correction expires on the next completed rep without a fresh detection', async () => {
  const time=fakeTime(), {player,calls}=browser(time);
  const stance='Place your feet about shoulder-width apart.';
  const hip='As you lower, move your hips back.';
  player.start(); player.cameraReady(); await settle(); player.observeReps(2);
  player.correction(stance); player.correction(hip);
  assert.equal(calls.sources.length,1);
  player.observeReps(3); calls.sources[0].end();
  assert.equal(calls.sources.length,1,'queued prior-rep hip cue is discarded');
  player.observeCorrectionEvidence({hips:'warranted'}); player.correction(hip);
  assert.equal(calls.sources.length,2,'fresh evidence can queue the correction');
  calls.sources[1].end();
  assert.equal(calls.sources.length,3,'transition leads to fresh cue');
  player.pause();
});

test('clearance from the prior batch rep retains its rep and permits a fresh later recurrence', async () => {
  const time=fakeTime(), {player,calls}=browser(time), cue='Place your feet about shoulder-width apart.';
  player.start(); player.cameraReady(); await settle(); player.observeReps(2);
  player.observeCorrectionEvidence({stance:'warranted'}); player.correction(cue);
  calls.sources[0].end();time.advance(5001);
  player.observeReps(3);
  player.observeCorrectionEvidence({stance:'cleared'},{stance:2});
  player.observeCorrectionEvidence({stance:'warranted'});player.correction(cue);
  assert.equal(calls.sources.length,2,'fresh evidence in next completed-rep index plays');
  player.pause();
});

test('a delayed iPhone correction is stopped if the completed-rep count changes before playback starts', async () => {
  const {player,media,caption}=browser({applePhone:true});
  const cue='Place your feet about shoulder-width apart.';
  player.start();media().end();player.cameraReady();await settle();player.observeReps(2);
  media().deferred=true;player.observeCorrectionEvidence({stance:'warranted'});player.correction(cue);
  const resolveOld=media().resolvePlay;
  player.observeReps(3);
  assert.equal(media().paused,true,'stale deferred audio is paused');
  resolveOld();await settle();
  assert.equal(caption.hidden,true,'stale cue never becomes the visible caption');
  player.pause();
});

test("coaching log records playback start and completion, never mere queueing", async () => {
  const {player, calls, window} = browser();
  const stages = [];
  window.ptCoachingLog = {latest: () => 42, playback: (id, state) => stages.push([id, state])};
  player.start(); player.cameraReady(); await settle();
  player.correction("Place your feet about shoulder-width apart.");
  assert.deepEqual(stages, [[42, "playing"]]);
  calls.sources[0].end();
  assert.deepEqual(stages, [[42, "playing"], [42, "spoken"]]);
  player.pause();
});

test("coaching log does not mark blocked iPhone playback as spoken", async () => {
  const {player, window, media} = browser({applePhone: true});
  const stages = [];
  window.ptCoachingLog = {latest: () => 52, playback: (id, state) => stages.push([id, state])};
  player.start(); media().end(); player.cameraReady(); await settle();
  media().blocked = true;
  player.correction("Place your feet about shoulder-width apart."); await settle();
  assert.deepEqual(stages, []);
  player.pause();
});
