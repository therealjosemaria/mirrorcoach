const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const script = fs.readFileSync(path.join(__dirname, "../apps/pt-plus-live/live-count.js"), "utf8");

function browser({webAudio = true, voices = [], failAudio = false, failSpeech = false, failCorrections = false, applePhone = false,
                  clock = performance} = {}) {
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
      return this.blocked ? Promise.reject(Error("Gesture required")) : Promise.resolve();
    }
    pause() { this.paused = true; }
    end() {
      this.ended = true;
      this.onended?.();
    }
  }

  const window = {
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
  };
  vm.runInNewContext(script, {
    window, document, performance: clock, AbortSignal,
    setTimeout, clearTimeout, Blob, URL: {
      createObjectURL(blob) {
        const url = "blob:test/" + nextURL++;
        urls.set(url, blob);
        return url;
      },
      revokeObjectURL(url) { calls.revoked.push(url); urls.delete(url); },
    },
  });
  return {player: window.ptLiveCount, calls, status, caption, retry, checks, document, context: () => context, media: () => media};
}

const settle = () => new Promise(resolve => setImmediate(resolve));

test("missing Michael clips show an unspoken correction and clear it on stop", async () => {
  const {player, calls, caption, status} = browser({failCorrections: true});
  player.start();
  player.cameraReady();
  await settle();
  player.correction("Lift your chest a little.");
  assert.equal(calls.speech.length, 0);
  assert.equal(caption.textContent, "Lift your chest a little.");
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
  player.correction("Lift your chest a little.");
  assert.equal(caption.textContent, "Lift your chest a little.");
  assert.equal(caption.hidden, false);
  assert.match(status.textContent, /voice unavailable/i);
  player.pause();
});

test("Michael's correction continues when a count arrives and repeated cues are suppressed", async () => {
  const {player, calls, caption} = browser();
  player.start();
  player.cameraReady();
  await settle();
  player.correction("Lift your chest a little.");
  assert.equal(calls.sources.length, 1);
  assert.equal(caption.textContent, "Lift your chest a little.");
  assert.equal(caption.hidden, false);
  player.correction("Lift your chest a little.");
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
  player.correction("Lift your chest a little.");
  assert.equal(calls.sources[0].stopped, true);
  assert.equal(calls.sources.length, 2);
  assert.equal(caption.textContent, "Lift your chest a little.");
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
  player.correction("Lift your chest a little.");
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
  player.correction("Lift your chest a little.");
  player.correction("As you lower, move your hips back.");
  now = 1500;
  calls.sources[0].end();
  assert.equal(calls.speech.length, 0);
  assert.equal(caption.hidden, true);
  assert.equal(calls.sources.length, 1);
  player.pause();
});

test("mocked Web Audio activates on the gesture and plays confirmed sprite slots only once", async () => {
  const {player, calls} = browser();
  assert.deepEqual(calls.assets, ["/squat-counts.mp3", "/coach-correction-stance.mp3", "/coach-correction-hip.mp3", "/coach-correction-torso.mp3"]);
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
  assert.equal(calls.assets.length, 4, "no per-count requests");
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
  assert.equal(calls.assets.length, 4);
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
  const {player, calls, caption, media} = browser({applePhone: true});
  const phrases = ["Place your feet about shoulder-width apart.",
    "As you lower, move your hips back.", "Lift your chest a little."];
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
  player.correction("Lift your chest a little.");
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
  player.correction("Lift your chest a little.");
  await settle();
  assert.equal(calls.media.at(-1).type, "audio/mpeg");
  assert.equal(calls.revoked.length, 2, "priming and interrupted count URLs released");
  assert.equal(caption.textContent, "Lift your chest a little.");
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
