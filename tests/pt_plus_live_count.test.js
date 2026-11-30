const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const script = fs.readFileSync(path.join(__dirname, "../apps/pt-plus-live/live-count.js"), "utf8");

function browser({webAudio = true, voices = [], failAudio = false, failSpeech = false} = {}) {
  const status = {textContent: "", hidden: true};
  const retry = {hidden: true, addEventListener(_, callback) { this.click = callback; }};
  const calls = {assets: [], resumes: 0, sources: [], speech: [], cancelled: 0};

  class MockAudioContext {
    state = "suspended";
    resume() {
      calls.resumes++;
      this.state = "running";
      return Promise.resolve();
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

  const window = {
    AudioContext: webAudio ? MockAudioContext : undefined,
    fetch(url) {
      calls.assets.push(url);
      return Promise.resolve({ok: true, arrayBuffer: () => new ArrayBuffer(16)});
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
  const elements = {"live-audio-status": status, "live-audio-retry": retry};
  vm.runInNewContext(script, {
    window, document: {getElementById: id => elements[id]}, performance, AbortSignal,
    setTimeout, clearTimeout,
  });
  return {player: window.ptLiveCount, calls, status, retry};
}

const settle = () => new Promise(resolve => setImmediate(resolve));

test("mocked Web Audio activates on the gesture and plays confirmed sprite slots only once", async () => {
  const {player, calls} = browser();
  assert.deepEqual(calls.assets, ["/squat-counts.mp3"]);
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
  assert.deepEqual(calls.assets, ["/squat-counts.mp3"], "no per-count requests");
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
