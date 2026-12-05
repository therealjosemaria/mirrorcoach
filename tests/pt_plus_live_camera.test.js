const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../apps/pt-plus-live/camera.js"), "utf8");
const workoutId = "11111111-1111-4111-8111-111111111111";
const batchType = "application/vnd.ptplus.live-frames";
const settled = () => new Promise(resolve => setImmediate(resolve));

function target(properties = {}) {
  const listeners = new Map();
  return Object.assign({
    addEventListener(type, callback) {
      if (!listeners.has(type)) listeners.set(type, []);
      listeners.get(type).push(callback);
    },
    dispatchEvent(event) {
      const results = (listeners.get(event.type) || []).map(callback => callback(event));
      return Promise.all(results);
    },
  }, properties);
}

function browser({manual = true, jpegBytes = 80, overlay = false, resuming = false} = {}) {
  let now = 1000;
  let id = 0;
  const timers = new Map();
  const trace = {requests: [], encodes: [], views: [], sounds: [], corrections: [], evidence: [], totals: [], resets: [], tracks: [], lines: [], paused: 0, audioReady: 0};
  let currentEvidence = {};
  const elements = {
    "camera-view": target({videoWidth: 640, videoHeight: 480, readyState: 2,
      clientWidth: 300, clientHeight: 300, currentTime: .2, play: () => Promise.resolve()}),
    "camera-on": target(),
    "camera-off": target(),
    "camera-facing": target({value: "default"}),
    "camera-status": target({dataset: {}}),
    "camera-detail": target(),
  };
  if (overlay) {
    elements["show-pose-landmarks"] = target({checked: true});
    elements["pose-landmarks"] = target({hidden: true, getContext: () => ({
      clearRect() {}, beginPath() {}, moveTo(...point) { trace.lines.push(point); },
      lineTo(...point) { trace.lines.push(point); }, stroke() {},
    })});
  }
  const main = {dataset: {stage: "setup"}, hasAttribute: () => manual};
  const window = target({
    isSecureContext: true,
    ptLiveCount: {
      start() {},
      cameraReady() {
        assert.equal(trace.encodes.length, 0, "recover output before capturing frames");
        assert.equal(main.dataset.stage, "active");
        trace.audioReady++;
      },
      reset(...args) { trace.resets.push(args); },
      observeReps(total) { trace.totals.push(total); },
      observeCorrectionEvidence(value) { currentEvidence = value || {}; trace.evidence.push(currentEvidence); },
      count(number) { trace.sounds.push(number); },
      correction(text) {
        const component = {"As you squat, lift your chest and keep it facing forward.": "torso", "As you lower, move your hips back.": "hips",
          "Place your feet about shoulder-width apart.": "stance"}[text];
        if (currentEvidence[component] !== "cleared") trace.corrections.push(text);
      },
      pause() { trace.paused++; },
    },
  });
  window.addEventListener("pt-workout-view", event => {
    trace.views.push(event.detail);
    main.dataset.stage = event.detail.stage;
  });
  const document = target({
    querySelector: () => main,
    getElementById: key => elements[key],
    createElement: () => ({
      getContext: () => ({drawImage() {}}),
      toBlob(callback) {
        trace.encodes.push(now);
        callback(new Blob([new Uint8Array(jpegBytes)], {type: "image/jpeg"}));
      },
    }),
  });
  const stream = () => {
    const track = target({readyState: "live", getSettings: () => ({}),
      stop() { this.readyState = "ended"; }});
    trace.tracks.push(track);
    return {getTracks: () => [track], getVideoTracks: () => [track]};
  };
  const json = data => ({ok: true, json: () => Promise.resolve(data)});
  const workout = (count = 0, stage = "active") => ({
    stage, current_reps: count, workout_id: workoutId, revision: 1, checks: [], ticket: "server-ticket",
  });
  vm.runInNewContext(source, {
    window, document, performance: {now: () => now}, Blob, AbortController, AbortSignal,
    Event, CustomEvent: class extends Event {
      constructor(type, {detail}) { super(type); this.detail = detail; }
    }, URLSearchParams,
    navigator: {mediaDevices: {
      getUserMedia(options) {
        assert.equal(options.audio, false);
        return Promise.resolve(stream());
      },
    }},
    fetch(url, options) {
      const call = {url, options};
      trace.requests.push(call);
      if (url === "/camera/open") {
        return Promise.resolve(json({capture: "test-lease", workout: workout(resuming ? 7 : 0, resuming ? "active" : "setup")}));
      }
      if (url === "/begin") return Promise.resolve(json({view: workout()}));
      if (url === "/camera/close") return Promise.resolve(json({}));
      assert.equal(url, "/camera/frame");
      return new Promise(resolve => { call.reply = body => resolve(json(body)); });
    },
    setTimeout(callback, delay) {
      timers.set(++id, {callback, when: now + delay});
      return id;
    },
    clearTimeout(timerId) { timers.delete(timerId); },
  });

  async function advance(ms, fresh = true) {
    const until = now + ms;
    for (;;) {
      const entry = Array.from(timers).sort((a, b) => a[1].when - b[1].when)[0];
      if (!entry || entry[1].when > until) break;
      const [timer, {when, callback}] = entry;
      timers.delete(timer);
      now = when;
      if (fresh) elements["camera-view"].currentTime = now / 1000;
      callback();
      await settled();
    }
    now = until;
  }

  async function packet(index) {
    const request = frames()[index];
    assert.ok(request, "frame request present");
    const {body, headers} = request.options;
    assert.equal(headers["Content-Type"], batchType);
    assert.equal(headers["X-PT-Capture"], "test-lease");
    assert.equal(headers["X-PT-Frame-Time"], undefined);
    assert.ok(body.size <= 140000);
    const wire = Buffer.from(await body.arrayBuffer());
    const stamps = [];
    for (let offset = 0; offset < wire.length;) {
      stamps.push(wire.readUInt32BE(offset));
      const size = wire.readUInt32BE(offset + 4);
      assert.equal(size, jpegBytes);
      offset += 8 + size;
      assert.ok(offset <= wire.length);
    }
    return {first: Number(headers["X-PT-Sequence"]), stamps};
  }

  const frames = () => trace.requests.filter(entry => entry.url === "/camera/frame");
  const row = (sequence, count, event, {armed = true, visible = true} = {}) => ({
    sequence, workout: {...workout(count), count_ready: armed, motion_ready: visible},
    events: event === undefined ? [] : [{kind: "count", text: String(event)}],
  });
  async function reply(index, rows) {
    frames()[index].reply({frames: rows});
    await settled();
  }
  async function begin() {
    await elements["camera-on"].dispatchEvent(new Event("click"));
    await settled();
  }
  async function finish() {
    await window.dispatchEvent(new Event("pt-camera-stop-request"));
    await settled();
  }
  return {advance, begin, finish, frames, packet, reply, row, trace, elements, window};
}

test("live frame replies deliver correction and confirmed count events", async () => {
  const live = browser();
  await live.begin();
  const result = live.row(0, 1, 1);
  result.events.unshift({kind: "correction", text: "As you squat, lift your chest and keep it facing forward."});
  await live.reply(0, [result]);
  assert.deepEqual(live.trace.corrections, ["As you squat, lift your chest and keep it facing forward."]);
  assert.deepEqual(live.trace.sounds, [1]);
});

test("new workout clears cue history but camera reconnection preserves it", async () => {
  const fresh = browser();
  await fresh.begin();
  assert.deepEqual(fresh.trace.resets, [[0, true, 0, workoutId]]);
  await fresh.finish();
  const resumed = browser({resuming: true});
  await resumed.begin();
  assert.deepEqual(resumed.trace.resets, [[7, false, 7, workoutId]]);
  await resumed.finish();
});

test("a stale frame cannot speak a correction but its confirmed count still arrives", async () => {
  const live = browser();
  await live.begin();
  await live.advance(1100);
  const result = live.row(0, 1, 1);
  result.events.unshift({kind: "correction", text: "As you squat, lift your chest and keep it facing forward."});
  await live.reply(0, [result]);
  assert.deepEqual(live.trace.corrections, []);
  assert.deepEqual(live.trace.sounds, [1]);
});

test("a fresh earlier frame in a batch is delivered when latest evidence is unknown", async () => {
  const live = browser();
  await live.begin();
  await live.advance(200);
  await live.reply(0, [live.row(0, 0)]);
  await live.advance(200);
  const batch = await live.packet(1);
  assert.ok(batch.stamps.length > 1);
  const rows = batch.stamps.map((_, index) => live.row(batch.first + index, 0));
  rows[0].events.push({kind: "correction", text: "As you squat, lift your chest and keep it facing forward."});
  await live.reply(1, rows);
  assert.deepEqual(live.trace.corrections, ["As you squat, lift your chest and keep it facing forward."]);
});

test("the latest frame can clear a still-fresh earlier correction", async () => {
  const live = browser();
  await live.begin();
  await live.advance(200);
  await live.reply(0, [live.row(0, 0)]);
  await live.advance(200);
  const batch = await live.packet(1);
  const rows = batch.stamps.map((_, index) => live.row(batch.first + index, 0));
  rows[0].events.push({kind: "correction", text: "As you squat, lift your chest and keep it facing forward."});
  rows.at(-1).correction_evidence = {torso: "cleared"};
  rows.at(-1).workout.total_reps = 12;
  await live.reply(1, rows);
  assert.deepEqual(live.trace.corrections, []);
  assert.equal(live.trace.totals.at(-1), 12);
});

test("a later clearance invalidates an older batch cue even if the latest view is unknown", async () => {
  for (const [component, text] of Object.entries({stance: "Place your feet about shoulder-width apart.",
    hips: "As you lower, move your hips back.", torso: "As you squat, lift your chest and keep it facing forward."})) {
    const live = browser();
    await live.begin(); await live.advance(300); await live.reply(0, [live.row(0, 0)]);
    await live.advance(200);
    const batch = await live.packet(1);
    assert.ok(batch.stamps.length >= 3);
    const rows = batch.stamps.map((_, index) => live.row(batch.first + index, 0));
    rows[0].events.push({kind: "correction", text});
    rows[1].correction_evidence = {[component]: "cleared"};
    rows[2].correction_evidence = {[component]: "unknown"};
    await live.reply(1, rows);
    assert.deepEqual(live.trace.corrections, [], component);
    await live.finish();
  }
});

test("fresh re-warranted evidence after a batch clearance can issue a new cue", async () => {
  const live = browser();
  await live.begin(); await live.advance(300); await live.reply(0, [live.row(0, 0)]);
  await live.advance(200);
  const batch = await live.packet(1);
  const rows = batch.stamps.map((_, index) => live.row(batch.first + index, 0));
  rows[0].events.push({kind: "correction", text: "As you squat, lift your chest and keep it facing forward."});
  rows[1].correction_evidence = {torso: "cleared"};
  rows[2].correction_evidence = {torso: "warranted"};
  rows[2].events.push({kind: "correction", text: "As you squat, lift your chest and keep it facing forward."});
  await live.reply(1, rows);
  assert.deepEqual(live.trace.corrections, ["As you squat, lift your chest and keep it facing forward."]);
  await live.finish();
});

test("slow acknowledgement leaves capture running and sends only the latest three waiting frames", async () => {
  const live = browser();
  await live.begin();
  assert.equal(live.trace.audioReady, 1);
  assert.deepEqual(live.trace.requests.map(row => row.url), ["/camera/open", "/begin", "/camera/frame"]);
  assert.deepEqual(await live.packet(0), {first: 0, stamps: [0]});
  await live.advance(535);
  assert.ok(live.trace.encodes.length >= 7, "the browser kept encoding while the first post waited");
  assert.equal(live.frames().length, 1);
  await live.reply(0, [live.row(0, 1, 1)]);
  const burst = await live.packet(1);
  assert.equal(burst.first, 1);
  assert.deepEqual(burst.stamps, [333, 417, 500]);
  await live.reply(1, [live.row(1, 1), live.row(2, 2, 2), live.row(3, 2, 3)]);
  assert.deepEqual(live.trace.sounds, [1, 2], "only the Pi's confirmed count is spoken");
  assert.equal(live.elements["camera-status"].dataset.readiness, "green");
});

test("one start runs before framing and the preview stays in sync as the trainee steps in and out", async () => {
  const live = browser();
  const status = live.elements["camera-status"];
  await live.begin();
  assert.equal(status.dataset.readiness, "amber");
  assert.equal(live.frames().length, 1, "start does not require preframing");
  await live.reply(0, [live.row(0, 0, undefined, {armed: false, visible: false})]);
  assert.equal(status.dataset.readiness, "amber");
  await live.advance(90);
  await live.reply(1, [live.row(1, 0, undefined, {armed: true, visible: false})]);
  assert.equal(status.dataset.readiness, "amber", "an armed counter by itself cannot make the preview green");
  await live.advance(90);
  await live.reply(2, [live.row(2, 0, undefined, {armed: false, visible: true})]);
  assert.equal(status.dataset.readiness, "amber", "a visible person still has to establish a starting pose");
  await live.advance(90);
  await live.reply(3, [live.row(3, 0)]);
  assert.equal(status.dataset.readiness, "green");
  await live.advance(90);
  await live.reply(4, [live.row(4, 1, 1)]);
  assert.equal(status.dataset.readiness, "green");
  assert.deepEqual(live.trace.sounds, [1]);
  await live.advance(90);
  await live.reply(5, [live.row(5, 1, undefined, {armed: false, visible: false})]);
  assert.equal(status.dataset.readiness, "amber");
  await live.advance(90);
  await live.reply(6, [live.row(6, 1)]);
  assert.equal(status.dataset.readiness, "green");
  assert.deepEqual(live.trace.sounds, [1], "reacquisition cannot invent or repeat a rep");

  await live.advance(1100, false);
  assert.equal(status.dataset.readiness, "amber", "an unchanged camera frame cannot keep a green light");
  assert.match(status.textContent, /fresh camera frames/);
  await live.advance(90);
  await live.reply(7, [live.row(7, 1)]);
  assert.equal(status.dataset.readiness, "green");
  await live.finish();
  assert.equal(status.dataset.readiness, "", "finishing normally is not a camera failure");
});

test("wire size splits available captures and old captures expire before the next send", async () => {
  const live = browser({jpegBytes: 65000});
  await live.begin();
  await live.advance(260);
  await live.reply(0, [live.row(0, 0)]);
  assert.deepEqual(await live.packet(1), {first: 1, stamps: [83, 167]});
  await live.reply(1, [live.row(1, 0), live.row(2, 0)]);
  assert.deepEqual(await live.packet(2), {first: 3, stamps: [250]});
  await live.advance(300);
  await live.advance(450, false);
  await live.reply(2, [live.row(3, 0)]);
  assert.equal(live.frames().length, 3, "no stale capture was sent");
  await live.advance(100);
  assert.equal((await live.packet(3)).first, 4, "discarded images did not consume sequence numbers");
});

test("a malformed suffix leaves every row unapplied and stops capture without retrying", async () => {
  const live = browser();
  await live.begin();
  await live.advance(190);
  await live.reply(0, [live.row(0, 0)]);
  assert.equal((await live.packet(1)).stamps.length, 2);
  const viewsBefore = live.trace.views.length;
  await live.reply(1, [live.row(1, 1, 1), live.row(4, 2, 2)]);
  assert.equal(live.trace.views.length, viewsBefore);
  assert.deepEqual(live.trace.sounds, []);
  assert.equal(live.trace.tracks[0].readyState, "ended");
  assert.equal(live.trace.requests.at(-1).url, "/camera/close");
  assert.match(live.elements["camera-status"].textContent, /Resume camera/);
  assert.equal(live.elements["camera-status"].dataset.readiness, "red");
});

test("Finish stops the track and discards pending and late frames before the Pi responds", async () => {
  const live = browser();
  await live.begin();
  await live.advance(300);
  const pending = live.frames()[0];
  await live.finish();
  assert.ok(pending.options.signal.aborted);
  assert.equal(live.trace.tracks[0].readyState, "ended");
  assert.equal(live.trace.requests.at(-1).url, "/camera/close");
  assert.equal(live.trace.paused, 1);
  await live.reply(0, [live.row(0, 1, 1)]);
  await live.advance(600);
  assert.equal(live.frames().length, 1);
  assert.deepEqual(live.trace.sounds, []);
});

test("the optional overlay maps fresh points to the contained video and never gates rep events", async () => {
  const live = browser({overlay: true});
  const toggle = live.elements["show-pose-landmarks"];
  const overlay = live.elements["pose-landmarks"];
  await live.begin();
  assert.equal(toggle.checked, false, "a browser-restored check is cleared at page load");
  assert.equal(live.frames()[0].options.headers["X-PT-Landmarks"], undefined);
  assert.equal(overlay.hidden, true);
  await live.reply(0, [live.row(0, 0)]);

  toggle.checked = true;
  await toggle.dispatchEvent(new Event("change"));
  await live.advance(90);
  assert.equal(live.frames()[1].options.headers["X-PT-Landmarks"], "1");
  const points = Array(33).fill(null);
  points[11] = [.25, .25];
  points[12] = [.75, .25];
  points[13] = [2, .4];
  await live.reply(1, [{...live.row(1, 1, 1), landmarks: points}]);
  assert.deepEqual(live.trace.sounds, [1]);
  assert.deepEqual(live.trace.lines, [[75, 93.75], [225, 93.75]]);
  assert.equal(overlay.hidden, false);

  await live.advance(850, false);
  assert.equal(overlay.hidden, true, "the lines cannot outlive their capture time");
  await live.advance(90);
  await live.reply(2, [{...live.row(2, 2, 2), landmarks: points}]);
  assert.equal(overlay.hidden, false);
  await live.advance(90);
  await live.reply(3, [{...live.row(3, 2), landmarks: null}]);
  assert.equal(overlay.hidden, true, "an absent pose clears the overlay");

  await live.advance(90);
  assert.equal(live.frames()[4].options.headers["X-PT-Landmarks"], "1");
  toggle.checked = false;
  await toggle.dispatchEvent(new Event("change"));
  await live.reply(4, [{...live.row(4, 3, 3), landmarks: points}]);
  assert.equal(overlay.hidden, true, "a reply in flight cannot turn it back on");
  assert.deepEqual(live.trace.sounds, [1, 2, 3]);
  await live.advance(90);
  assert.equal(live.frames()[5].options.headers["X-PT-Landmarks"], undefined);
  await live.finish();
});

test("legacy guided mode retains its single JPEG and absolute frame-time header", async () => {
  const live = browser({manual: false});
  await live.begin();
  assert.deepEqual(live.trace.requests.map(row => row.url), ["/camera/open", "/camera/frame"]);
  const [frame] = live.frames();
  assert.equal(frame.options.headers["Content-Type"], "image/jpeg");
  assert.equal(frame.options.headers["X-PT-Frame-Time"], "1.000");
  await live.advance(300);
  assert.equal(live.trace.encodes.length, 1);
  frame.reply(live.row(0, 1, 1));
  await settled();
  assert.deepEqual(live.trace.sounds, []);
});

test('a correction captured before a completed rep is not attributed to the next rep in a batch', async () => {
  const live = browser();
  await live.begin();
  await live.advance(200);
  await live.reply(0, [live.row(0, 2)]);
  await live.advance(200);
  const packet = await live.packet(1);
  assert.ok(packet.stamps.length >= 2);
  const rows = packet.stamps.map((_,i) => live.row(packet.first+i, i ? 3 : 2));
  rows[0].correction_evidence = {stance:'warranted'};
  rows[0].events.push({kind:'correction',text:'Place your feet about shoulder-width apart.'});
  await live.reply(1, rows);
  assert.deepEqual(live.trace.corrections, []);
  await live.finish();
});


test("camera reports warranted evidence to the coaching log even when no speech is offered", async () => {
  const live = browser();
  const observed = [];
  live.window.ptCoachingLog = {observe: row => observed.push(row.correction_evidence)};
  await live.begin();
  const result = live.row(0, 0);
  result.correction_evidence = {stance: "warranted"};
  await live.reply(0, [result]);
  assert.equal(observed.length, 1);
  assert.equal(observed[0].stance, "warranted");
  assert.deepEqual(live.trace.corrections, []);
  assert.deepEqual(live.trace.sounds, []);
  await live.finish();
});
