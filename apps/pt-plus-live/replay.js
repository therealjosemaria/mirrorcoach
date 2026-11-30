(() => {
  const byId = id => document.getElementById(id);
  const video = byId("replay-view");
  const file = byId("file");
  const start = byId("start");
  const stop = byId("stop");
  const sample = byId("load-sample");
  const link = byId("source-link");
  const load = byId("load-link");
  const paste = byId("paste-link");
  const target = byId("rep-target");
  const speech = byId("speech");
  const full = byId("full-workout");
  const sets = byId("sets-target");
  const save = byId("save-plan");
  const begin = byId("begin");
  const continuePanel = byId("replay-continue");
  const pause = byId("pause");
  const nextSet = byId("next-set");
  const endWorkout = byId("finish-workout");
  const sourceStatus = byId("source-status");
  const runStatus = byId("run-status");
  const voiceStatus = byId("audio-status");
  const retryAudio = byId("retry-coach-audio");
  const replayKey = document.querySelector('meta[name="replay-session"]').content;
  const sizeLimit = 64 * 1024 * 1024;
  const frameStep = 0.1;
  const canvas = document.createElement("canvas");
  const pixels = canvas.getContext("2d", {alpha: false});
  const sampleURL = "https://www.dvidshub.net/video/551837/stationary-squat";
  const catalogue = fetch("/replay/catalogue", {cache: "no-store"}).then(r => r.ok ? r.json() : {}).catch(() => ({}));
  let selected, objectURL, loadID = 0, sourceRequest, run;
  let sequence = 0, repCount = 0;

  catalogue.then(entries => { sample.hidden = !Object.hasOwn(entries, sampleURL); });

  function clearSource() {
    sourceRequest?.abort();
    sourceRequest = undefined;
    loadID += 1;
    selected = undefined;
    video.pause();
    video.removeAttribute("src");
    video.load();
    video.hidden = true;
    if (objectURL) URL.revokeObjectURL(objectURL);
    objectURL = undefined;
    start.disabled = true;
    byId("credit").hidden = true;
  }

  function chooseVideo(blob, name, credit) {
    if (!blob.size || blob.size > sizeLimit) {
      sourceStatus.textContent = "Choose a video file up to 64 MB.";
      return;
    }
    selected = {name, credit};
    objectURL = URL.createObjectURL(blob);
    video.src = objectURL;
    video.load();
    sourceStatus.textContent = "Checking video…";
  }

  video.addEventListener("loadedmetadata", () => {
    if (!selected || run) return;
    if (!video.videoWidth || !video.videoHeight || !Number.isFinite(video.duration)
        || video.duration < 1 || video.duration > 180) {
      clearSource();
      sourceStatus.textContent = "Choose a video between one second and three minutes.";
      return;
    }
    video.hidden = false;
    start.disabled = false;
    byId("credit").textContent = selected.credit ?? "";
    byId("credit").hidden = !selected.credit;
    sourceStatus.textContent = selected.name + " is ready.";
  });

  video.addEventListener("error", () => {
    if (!selected) return;
    if (run) finish(run, "The browser could not decode the video.");
    else {
      clearSource();
      sourceStatus.textContent = "The browser could not read this video. Try a working MP4 or WebM.";
    }
  });

  file.addEventListener("change", () => {
    if (run) return;
    const picked = file.files[0];
    clearSource();
    if (!picked) {
      sourceStatus.textContent = "Choose a video to begin.";
      return;
    }
    if (!/\.(mp4|webm|mov)$/i.test(picked.name) || (picked.type && !picked.type.startsWith("video/"))) {
      sourceStatus.textContent = "Choose an MP4, WebM or MOV video.";
      return;
    }
    chooseVideo(picked, picked.name, null);
  });

  async function chooseLink(input) {
    if (run) return;
    clearSource();
    file.value = "";
    const id = loadID;
    const entries = await catalogue;
    if (id !== loadID || run) return;
    if (!input.trim()) {
      sourceStatus.textContent = "Paste or type a video link first.";
      link.focus();
      return;
    }
    let url;
    try {
      const reference = new URL(input.trim());
      if (reference.protocol === "https:" && !reference.port && !reference.username && !reference.password) {
        const validHost = ["youtube.com", "www.youtube.com", "m.youtube.com"].includes(reference.hostname);
        const segments = reference.pathname.split("/").filter(Boolean);
        const id = validHost && reference.pathname === "/watch" ? reference.searchParams.get("v") :
          validHost && segments.length === 2 && segments[0] === "shorts" ? segments[1] :
          reference.hostname === "youtu.be" && segments.length === 1 ? segments[0] : null;
        url = id && /^[a-zA-Z0-9_-]{11}$/.test(id) ? "https://www.youtube.com/watch?v=" + id : reference.origin + reference.pathname.replace(/\/$/, "");
      }
    } catch {}
    if (!url || !Object.hasOwn(entries, url)) {
      sourceStatus.textContent = "This link is outside the approved video catalogue. Choose a local video file.";
      return;
    }
    const item = entries[url];
    sourceStatus.textContent = "Loading the approved video…";
    const request = new AbortController();
    sourceRequest = request;
    try {
      const response = await fetch(item.path, {cache: "no-store", signal: request.signal});
      const length = Number(response.headers.get("Content-Length"));
      if (!response.ok || response.headers.get("Content-Type") !== "video/mp4" || !(length > 0 && length <= sizeLimit)) {
        throw Error("The approved video is unavailable.");
      }
      const blob = await response.blob();
      if (id === loadID) chooseVideo(blob, item.name, item.credit);
    } catch {
      if (id === loadID) sourceStatus.textContent = "The approved video is unavailable. Choose a local file.";
    }
  }

  load.addEventListener("click", () => chooseLink(link.value));
  paste.addEventListener("click", async () => {
    if (run) return;
    link.focus();
    try {
      const value = (await navigator.clipboard.readText()).trim();
      if (run) return;
      if (!value) throw Error("Clipboard is empty");
      link.value = value.slice(0, link.maxLength);
      sourceStatus.textContent = "Link pasted. Tap Load video.";
    } catch {
      if (!run) sourceStatus.textContent = "Touch and hold inside the link box, then choose Paste.";
    }
  });
  link.addEventListener("keydown", event => {
    if (event.key !== "Enter" || event.shiftKey) return;
    event.preventDefault();
    chooseLink(link.value);
  });
  sample.addEventListener("click", () => chooseLink(sampleURL));

  full.addEventListener("change", () => {
    byId("sets-label").hidden = sets.hidden = !full.checked;
    byId("reps-label").textContent = full.checked ? "Reps per set" : "Stop counting after this many reps";
    target.value = full.checked ? "6" : "30";
  });

  function toggleRunning(running) {
    for (const control of [file, link, load, paste, sample, full, speech]) control.disabled = running;
    stop.disabled = !running;
    target.disabled = running && !full.checked;
    if (!running) {
      for (const button of [save, pause, nextSet, endWorkout]) button.hidden = true;
      continuePanel.hidden = true;
      sets.disabled = false;
    }
    start.disabled = running || !selected;
  }

  async function request(action, ctx, extra = {}) {
    const headers = {"X-PT-Replay": replayKey, ...extra.headers};
    if (ctx.lease) headers["X-PT-Capture"] = ctx.lease;
    const response = await fetch("/replay/" + action, {
      method: "POST", body: extra.body ?? "", headers, signal: extra.signal,
      cache: "no-store", keepalive: action === "close",
    });
    if (!response.ok) {
      const problem = await response.json().catch(() => ({}));
      throw Object.assign(Error(problem.message || "The private replay request was rejected."), {http: response.status});
    }
    return response;
  }

  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
  function seekFrame(seconds, signal) {
    return new Promise((resolve, reject) => {
      const settle = error => {
        clearTimeout(timeout);
        video.removeEventListener("seeked", ready);
        video.removeEventListener("loadeddata", ready);
        signal.removeEventListener("abort", abort);
        if (error) reject(error);
        else resolve();
      };
      const ready = () => {
        if (!video.seeking && video.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA) settle();
      };
      const abort = () => settle(new DOMException("Replay stopped", "AbortError"));
      const timeout = setTimeout(() => settle(Error("The browser could not decode a replay frame.")), 3000);
      if (signal.aborted) return abort();
      signal.addEventListener("abort", abort, {once: true});
      video.addEventListener("seeked", ready);
      video.addEventListener("loadeddata", ready);
      try {
        if (video.currentTime !== seconds) video.currentTime = seconds;
        ready();
      } catch (error) {
        settle(error);
      }
    });
  }

  function render(data, mediaTime) {
    const status = data.workout;
    if (run) {
      run.workout = status;
      if (["active", "rest", "complete"].includes(status.stage)) run.everActive = true;
    }
    repCount = data.total_reps;
    byId("count").textContent = String(repCount);
    if (Number.isInteger(data.sequence)) byId("frames").textContent = String(data.sequence + 1);
    byId("video-time").textContent = mediaTime.toFixed(1) + " s";
    runStatus.textContent = status.stage === "complete" ? "Rep target reached." : status.stage === "active" ?
      "Reviewing video…" : "Video playing. Checking when counting can start.";
    const countingStatus = status.counting_status;
    byId("count-state").textContent = status.vision_ready
      ? (status.replay_view === "side" ? "Side view ready. Tracking the visible leg." : "Full body ready.")
      : countingStatus;
    byId("guidance").textContent = status.cue ?? "";
    if (run?.full) {
      const setup = ["waiting_plan", "waiting_readiness"].includes(status.stage);
      const active = status.stage === "active";
      const usable = active || status.stage === "rest";
      const plan = status.saved;
      sets.disabled = target.disabled = !setup;
      save.hidden = !setup;
      continuePanel.hidden = !setup;
      begin.disabled = false;
      byId("replay-start-state").textContent = data.start_requested
        ? "Start confirmed. " + (status.vision_ready ? "Ready to count." : countingStatus)
        : "Confirm your plan here. The replay does not use your microphone.";
      pause.hidden = !usable;
      nextSet.hidden = !active || status.sets_done + 1 >= status.sets;
      nextSet.disabled = data.paused || !status.vision_ready || !status.current_reps;
      endWorkout.hidden = !setup && !usable;
      endWorkout.disabled = data.paused;
      byId("sets").textContent = String(status.sets_done);
      byId("current-reps").textContent = String(status.current_reps);
      byId("timer").textContent = Math.floor(status.elapsed / 60) + ":" + String(status.elapsed % 60).padStart(2, "0");
      if (plan && run.revision !== status.revision && setup) {
        [sets.value, target.value] = plan;
      }
      run.revision = status.revision;
      if (data.paused) runStatus.textContent = "Replay paused.";
      else if (status.stage === "rest") runStatus.textContent = "Resting. Start the next set when ready.";
      else if (status.stage === "stopped") runStatus.textContent = "Workout ended.";
      else if (setup && !data.start_requested) runStatus.textContent = status.message;
    }
    return status.stage;
  }

  async function analyze(ctx) {
    const scale = Math.min(1, 480 / Math.max(video.videoWidth, video.videoHeight));
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    // For a recording, move on only when the current frame has been processed.
    // Browser scheduling and network latency must not select the motion samples.
    for (let slot = 0; run === ctx;) {
      const instant = (slot + .5) * frameStep;
      if (instant >= video.duration) return;
      if (ctx.paused) {
        await wait(80);
        continue;
      }
      const started = performance.now();
      await seekFrame(instant, ctx.playback.signal);
      if (run !== ctx) return;
      if (ctx.paused) continue;
      pixels.drawImage(video, 0, 0, canvas.width, canvas.height);
      const image = await new Promise(resolve => canvas.toBlob(resolve, "image/jpeg", .70));
      if (run !== ctx) break;
      if (ctx.paused) continue;
      if (!image || image.size > 140000) throw Error("One video frame was too large to process.");
      const number = sequence;
      const controller = new AbortController();
      ctx.pending = controller;
      const timeout = setTimeout(() => controller.abort(), 2000);
      try {
        ctx.frameInFlight = request("frame", ctx, {body: image, signal: controller.signal, headers: {
          "Content-Type": "image/jpeg", "X-PT-Sequence": String(number),
          "X-PT-Frame-Time": instant.toFixed(3),
        }}).then(reply => reply.json());
        const data = await ctx.frameInFlight;
        if (run !== ctx) return;
        if (data.sequence !== number || !Number.isInteger(data.total_reps)) throw Error("Unexpected frame response.");
        render(data, instant);
        sequence++;
        slot++;
      } finally {
        clearTimeout(timeout);
        ctx.frameInFlight = undefined;
        if (ctx.pending === controller) ctx.pending = undefined;
      }
      const delay = frameStep * 1000 - (performance.now() - started);
      if (delay > 0) await wait(delay);
    }
  }

  function prepareCoachAudio(ctx) {
    try {
      ctx.audio ??= new (window.AudioContext || window.webkitAudioContext)();
      return ctx.audio.resume().then(() => ctx.audio.state === "running").catch(() => false);
    } catch {
      return Promise.resolve(false);
    }
  }

  function startCoachAudio(ctx, ready) {
    if (ctx.voiceStarted || !ctx.lease) return;
    ctx.voiceStarted = true;
    retryAudio.hidden = true;
    voiceStatus.textContent = "Starting coach audio…";
    Promise.race([ready, wait(2000).then(() => false)]).then(canPlay => {
      if (run !== ctx) return;
      if (!canPlay) throw Error("Browser playback requires a tap");
      return speak(ctx);
    }).catch(() => {
      if (run !== ctx) return;
      ctx.voiceStarted = false;
      retryAudio.hidden = false;
      voiceStatus.textContent = "Coach audio is unavailable. The video and counter can continue.";
    });
  }

  async function speak(ctx) {
    await request("voice-enable", ctx, {headers: {"X-PT-Spoken-Count": speech.checked ? "yes" : "no"}});
    if (run !== ctx) return;
    voiceStatus.textContent = ctx.full ? "Coach audio enabled." : "Spoken counts enabled.";
    while (run === ctx) {
      if (ctx.paused) { await wait(130); continue; }
      const state = await (await request("voice-state", ctx)).json();
      const id = state.cue?.cue_id;
      if (run !== ctx) return;
      if (id && id !== ctx.lastCue) {
        ctx.lastCue = id;
        try {
          const wave = await request("voice-cue", ctx, {body: String(id)});
          const decoded = await ctx.audio.decodeAudioData(await wave.arrayBuffer());
          if (run !== ctx) return;
          if (ctx.paused) {
            await request("voice-cancel", ctx, {body: String(id)});
            continue;
          }
          if (state.cue.framing) {
            const latest = await (await request("voice-state", ctx)).json();
            if (run !== ctx) return;
            if (ctx.paused || latest.framing_playback !== id) {
              await request("voice-cancel", ctx, {body: String(id)});
              continue;
            }
          }
          const source = ctx.audio.createBufferSource();
          ctx.sound = source;
          source.buffer = decoded;
          source.connect(ctx.audio.destination);
          let canceled = false;
          let checking = false;
          const monitor = setInterval(async () => {
            if (checking || ctx.sound !== source) return;
            checking = true;
            try {
              const latest = state.cue.framing && (await (await request("voice-state", ctx)).json());
              if (run === ctx && ctx.sound === source && (ctx.paused ||
                  state.cue.stage && ctx.workout?.stage !== state.cue.stage ||
                  latest && latest.framing_playback !== id)) {
                canceled = true;
                try { source.stop(); } catch {}
              }
            } catch {} finally { checking = false; }
          }, 200);
          try {
            await new Promise(resolve => {
              source.onended = resolve;
              source.start();
              window.ptCaptions?.show(id, state.cue.text);
            });
          } finally {
            clearInterval(monitor);
            window.ptCaptions?.clear(id);
          }
          if (run !== ctx) return;
          ctx.sound = undefined;
          await request(canceled || ctx.paused ? "voice-cancel" : "voice-ended", ctx, {body: String(id)});
        } catch (error) {
          if (run !== ctx) return;
          await request("voice-cancel", ctx, {body: String(id)}).catch(() => {});
          if (error.http !== 409) throw error;
        }
      }
      await wait(130);
    }
  }

  async function finish(ctx, message) {
    if (run !== ctx) return;
    run = undefined;
    ctx.pending?.abort();
    ctx.playback.abort();
    const count = repCount;
    const frames = byId("frames").textContent;
    if (ctx.sound) {
      try { ctx.sound.stop(); } catch {}
    }
    window.ptCaptions?.clear();
    ctx.audio?.close().catch(() => {});
    retryAudio.hidden = true;
    clearSource();
    file.value = "";
    toggleRunning(false);
    sourceStatus.textContent = "Choose a video to run another test.";
    runStatus.textContent = message + " " + count + (count === 1 ? " rep" : " reps") + ", " + frames + " frames.";
    byId("count-state").textContent = "";
    if (ctx.lease) await request("close", ctx).catch(() => {});
  }

  start.addEventListener("click", async () => {
    if (run || !selected) return;
    const reps = Number(target.value);
    if (!Number.isInteger(reps) || reps < 1 || reps > 30) {
      runStatus.textContent = "Choose a rep target from 1 to 30.";
      target.focus();
      return;
    }
    const setsCount = full.checked ? Number(sets.value) : 1;
    if (!Number.isInteger(setsCount) || setsCount < 1 || setsCount > 8) {
      runStatus.textContent = "Choose a set target from 1 to 8.";
      sets.focus();
      return;
    }
    const ctx = {full: full.checked, playback: new AbortController()};
    for (const id of ["set-measure", "set-reps-measure", "timer-measure"]) byId(id).hidden = !ctx.full;
    run = ctx;
    sequence = repCount = 0;
    byId("count").textContent = "0";
    byId("frames").textContent = "0";
    byId("video-time").textContent = "0.0 s";
    byId("guidance").textContent = "";
    voiceStatus.textContent = "";
    retryAudio.hidden = true;
    toggleRunning(true);
    runStatus.textContent = "Opening a private test session…";
    const audioReady = speech.checked || ctx.full ? prepareCoachAudio(ctx) : null;
    try {
      const opened = await (await request("open", ctx, {headers: {"X-PT-Reps": String(reps), "X-PT-Sets": String(setsCount),
        "X-PT-Replay-Mode": ctx.full ? "workout" : "count"}})).json();
      ctx.lease = opened.capture;
      if (run !== ctx) {
        await request("close", ctx).catch(() => {});
        return;
      }
      if (audioReady) startCoachAudio(ctx, audioReady);
      await analyze(ctx);
      if (run === ctx && ctx.voiceStarted) await wait(ctx.full ? 4600 : 800);
      await finish(ctx, ctx.everActive ? "Replay finished." : "Replay ended before the squat view was ready for counting.");
    } catch (error) {
      await finish(ctx, error.name === "AbortError" ? "The Pi stopped confirming frames." : error.message);
    }
  });

  retryAudio.addEventListener("click", () => {
    const ctx = run;
    if (!ctx) return;
    ctx.lastCue = undefined;
    startCoachAudio(ctx, prepareCoachAudio(ctx));
  });
  async function control(action, body) {
    const ctx = run;
    if (!ctx?.lease) return;
    try {
      const result = await (await request(action, ctx, {body})).json();
      if (run === ctx) render(result, video.currentTime);
    } catch {
      if (run === ctx) runStatus.textContent = "That control is unavailable. Check the workout state and try again.";
    }
  }

  save.addEventListener("click", () => {
    if (run && sets.reportValidity() && target.reportValidity()) {
      control("save-plan", [run.revision, sets.value, target.value].join(" "));
    }
  });
  begin.addEventListener("click", () => {
    if (run && sets.reportValidity() && target.reportValidity()) {
      control("begin", [run.revision, sets.value, target.value].join(" "));
    }
  });
  nextSet.addEventListener("click", () => { if (run) control("next-set", String(run.revision)); });
  endWorkout.addEventListener("click", () => { if (run) control("finish", String(run.revision)); });
  pause.addEventListener("click", async () => {
    const ctx = run;
    if (!ctx?.lease || pause.disabled) return;
    pause.disabled = true;
    const previous = Boolean(ctx.paused);
    try {
      if (!previous) {
        ctx.paused = true;
        window.ptCaptions?.clear();
        try { ctx.sound?.stop(); } catch {}
        await ctx.frameInFlight;
        if (run !== ctx) return;
      }
      const result = await (await request(previous ? "resume" : "pause", ctx)).json();
      if (run !== ctx) return;
      ctx.paused = result.paused;
      pause.textContent = ctx.paused ? "Resume" : "Pause";
      render(result, video.currentTime);
    } catch {
      if (run === ctx) {
        ctx.paused = previous;
        runStatus.textContent = "Could not change playback. Try again.";
      }
    } finally {
      pause.disabled = false;
    }
  });

  stop.addEventListener("click", () => { if (run) finish(run, "Replay stopped."); });
  window.addEventListener("pagehide", () => {
    if (run) finish(run, "Replay closed.");
    else clearSource();
  });
})();
