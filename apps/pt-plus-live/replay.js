(() => {
  const byId = id => document.getElementById(id);
  const video = byId("replay-view");
  const file = byId("file");
  const start = byId("start");
  const stop = byId("stop");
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
  const countState = byId("count-state");
  const voiceStatus = byId("audio-status");
  const retryAudio = byId("retry-coach-audio");
  const replaySession = document.querySelector('meta[name="replay-session"]');
  const sizeLimit = 64 * 1024 * 1024;
  const linkedVideoTypes = new Set(["video/mp4", "video/webm", "video/quicktime"]);
  const frameStep = 0.1;
  const batchLimit = 140000;
  const frameBatchType = "application/vnd.ptplus.replay-frames";
  const shortClipSeconds = 8;
  const startingBuffer = 2.4;
  const maximumStartingBuffer = 7.2;
  const maximumLookahead = 4;
  const canvas = document.createElement("canvas");
  const pixels = canvas.getContext("2d", {alpha: false});
  const sampleURL = "https://www.dvidshub.net/video/551837/stationary-squat";
  const sampleMedia = "https://d34w7g4gy10iej.cloudfront.net/video/1709/DOD_104849840/DOD_104849840-512x288-442k.mp4";
  const dvidsDisclaimer = "The appearance of U.S. Department of War (DoW) visual information does not imply or constitute DoW endorsement.";
  const publicReplay = Boolean(window.ptPlusPublicConnection);
  const catalogue = fetch("/replay/catalogue", {cache: "no-store"}).then(r => r.ok ? r.json() : {}).catch(() => ({}));
  let selected, objectURL, loadID = 0, sourceRequest, run;
  let sequence = 0, repCount = 0;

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
      sourceStatus.textContent = "Use a video up to 64 MB.";
      return;
    }
    selected = {name, credit};
    byId("replay-count").hidden = true;
    showStatus(countState, "");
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

  file?.addEventListener("change", () => {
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

  function directVideo(reference) {
    if (!publicReplay || !reference) return null;
    if (reference === sampleURL || reference === sampleMedia) return {
      source: sampleMedia, name: "Stationary Squat · U.S. Marine Corps",
      credit: "Stationary Squat by CPT Matthew Holfinger, via DVIDS. " + dvidsDisclaimer,
    };
    const {origin, pathname} = new URL(reference);
    if (origin === "https://d34w7g4gy10iej.cloudfront.net" &&
        /^\/video\/\d{4}\/(DOD_\d+)\/\1(?:-\d+x\d+-\d+k)?\.mp4$/.test(pathname)) {
      return {source: reference, name: "DVIDS video", credit: dvidsDisclaimer};
    }
    if (isCommonsVideo({origin, pathname})) {
      return {source: reference, name: "Wikimedia Commons video", credit: "Source: Wikimedia Commons."};
    }
    return null;
  }

  function isCommonsVideo({origin, pathname}) {
    return origin === "https://upload.wikimedia.org" && !/%(?:2f|5c)/i.test(pathname) &&
      /^\/wikipedia\/commons\/(?:transcoded\/)?[a-f0-9]\/[a-f0-9]{2}\/[^/]+(?:\/[^/]+)?\.(?:mp4|webm|mov)$/i.test(pathname);
  }

  function commonsFileTitle(reference) {
    if (!publicReplay || !reference) return null;
    const {origin, pathname} = new URL(reference);
    if (origin !== "https://commons.wikimedia.org" || !pathname.startsWith("/wiki/")) return null;
    try {
      const title = decodeURIComponent(pathname.slice("/wiki/".length));
      return title.length <= 260 && /^File:[^/\\|#\[\]{}<>\x00-\x1f\x7f]+\.(?:mp4|webm|mov)$/i.test(title) ? title : null;
    } catch {
      return null;
    }
  }

  async function resolveCommonsFile(title, options) {
    const api = new URL("https://commons.wikimedia.org/w/api.php");
    api.search = new URLSearchParams({
      action: "query", format: "json", formatversion: "2", origin: "*", redirects: "1",
      titles: title, prop: "imageinfo", iiprop: "url|mime|size",
    });
    const response = await window.fetch(api.href, options);
    if (!response.ok) throw Error("Commons lookup failed.");
    const page = (await response.json())?.query?.pages?.[0];
    const info = page?.imageinfo?.[0];
    if (page?.ns !== 6 || typeof page.title !== "string" || !info || !linkedVideoTypes.has(info.mime) ||
        !Number.isInteger(info.size) || info.size <= 0 || info.size > sizeLimit) throw Error("Unsupported Commons file.");
    const videoURL = new URL(info.url);
    if (!isCommonsVideo(videoURL) || videoURL.username || videoURL.password) {
      throw Error("Unexpected Commons media address.");
    }
    return {source: videoURL.origin + videoURL.pathname, name: page.title.slice(5).replace(/_/g, " ").replace(/\.[^.]+$/, ""),
      credit: "Source: Wikimedia Commons."};
  }

  async function readLinkedVideo(response, signal) {
    const type = response.headers.get("Content-Type")?.split(";", 1)[0]?.toLowerCase();
    const length = Number(response.headers.get("Content-Length"));
    if (!response.ok || !linkedVideoTypes.has(type) ||
        !response.body || length > sizeLimit) throw Error("Unsupported video response.");
    const reader = response.body.getReader();
    const parts = [];
    let size = 0;
    try {
      for (;;) {
        signal.throwIfAborted();
        const {done, value} = await reader.read();
        if (done) break;
        size += value.byteLength;
        if (size > sizeLimit) throw Error("Video exceeds the size limit.");
        parts.push(value);
      }
    } finally {
      await reader.cancel().catch(() => {});
      reader.releaseLock();
    }
    return new Blob(parts, {type});
  }

  async function chooseLink(input) {
    if (run) return;
    sourceRequest?.abort();
    const id = ++loadID;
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
    const direct = directVideo(url);
    const commons = commonsFileTitle(url);
    const entries = direct || commons || !url ? {} : await catalogue;
    if (id !== loadID || run) return;
    const item = direct ?? (url && Object.hasOwn(entries, url) ? entries[url] : null);
    if (!item && !commons) {
      sourceStatus.textContent = publicReplay
        ? "Use a Wikimedia Commons video page or a supported direct video link."
        : "PT Plus can only analyze links in its video catalogue. Use Choose a video file for this clip.";
      return;
    }
    sourceStatus.textContent = "Loading video from link…";
    const request = new AbortController();
    sourceRequest = request;
    try {
      const signal = AbortSignal.any([request.signal, AbortSignal.timeout(30000)]);
      const options = {cache: "no-store", signal, redirect: "error"};
      const browserOptions = {
        ...options, mode: "cors", credentials: "omit", referrerPolicy: "no-referrer",
      };
      const linked = commons ? await resolveCommonsFile(commons, browserOptions) : direct;
      if (id !== loadID || run) return;
      const response = linked ? await window.fetch(linked.source, browserOptions) : await fetch(item.path, options);
      const blob = await readLinkedVideo(response, signal);
      if (!blob.size) throw Error("Empty video response.");
      if (id === loadID && !run) {
        clearSource();
        if (file) file.value = "";
        const {name, credit} = linked ?? item;
        chooseVideo(blob, name, credit);
      }
    } catch {
      request.abort();
      if (id === loadID) sourceStatus.textContent = publicReplay
        ? "Check that the link points to a supported video up to 64 MB."
        : "This video could not be loaded. Check the link or choose a file up to 64 MB.";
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

  full.addEventListener("change", () => {
    byId("sets-label").hidden = sets.hidden = !full.checked;
    byId("reps-label").textContent = full.checked ? "Reps per set" : "Stop counting after this many reps";
    byId("replay-start-help").textContent = full.checked
      ? "Start replay confirms your plan. Playback may slow down during the workout rehearsal."
      : "PT Plus checks the video before playing it at normal speed.";
    target.value = full.checked ? "6" : "30";
  });

  function toggleRunning(running) {
    for (const control of [link, load, paste, full, speech]) control.disabled = running;
    if (file) file.disabled = running;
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
    const headers = {"X-PT-Replay": ctx.key, ...extra.headers};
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
  function seekFrame(media, seconds, signal) {
    return new Promise((resolve, reject) => {
      let requested = false;
      const settle = error => {
        clearTimeout(timeout);
        for (const event of ["loadedmetadata", "loadeddata", "seeked"]) media.removeEventListener(event, ready);
        signal.removeEventListener("abort", abort);
        if (error) reject(error);
        else resolve();
      };
      const ready = () => {
        if (media.readyState < HTMLMediaElement.HAVE_METADATA) return;
        try {
          if (!requested) {
            requested = true;
            if (media.currentTime !== seconds) media.currentTime = seconds;
          }
          if (!media.seeking && media.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA) settle();
        } catch (error) {
          settle(error);
        }
      };
      const abort = () => settle(new DOMException("Replay stopped", "AbortError"));
      const timeout = setTimeout(() => settle(Error("The browser could not decode a replay frame.")), 3000);
      if (signal.aborted) return abort();
      signal.addEventListener("abort", abort, {once: true});
      for (const event of ["loadedmetadata", "loadeddata", "seeked"]) media.addEventListener(event, ready);
      ready();
    });
  }

  function showStatus(element, text) {
    if (element.textContent !== text) element.textContent = text;
  }

  function showReadiness(ctx, status) {
    const reason = status.counting_status;
    const note = status.vision_ready
      ? ({
        "side": "Side view ready. Tracking the visible leg.",
        "upper-leg": "Side view ready. Tracking the hip and knee for counts.",
      }[status.replay_view] ?? "Full body ready.")
      : ({
          "Turn toward more light.": "This section is too dark to track. If it stays blocked, try a brighter recording.",
          "Move away from the glare.": "Glare makes this section hard to track. If it stays blocked, try another recording.",
          "The replay needs a clear view so the person's head and shoes are visible.":
            "The person’s head and shoes need to be visible. If they stay out of frame, choose a full-body recording.",
          "Step back until I can see your head and both feet.":
            "Counting needs a clear view of the person’s head and both feet. Try a head-to-shoes recording.",
          "Keep your whole body in view, with space above your head and below your shoes.":
            "The recording needs space above the head and below the shoes for counting.",
          "Keep the phone on its stand so I can see you clearly.":
            "This section is too blurry to track. If it stays blocked, try a steadier recording.",
        }[reason] ?? reason ?? "Looking for a clear view of the squat.");
    if (reason !== "Full body in frame awaits a fresh frame.") ctx.readinessNote = note;
    showStatus(countState, note);
  }

  function render(data, mediaTime) {
    const status = data.workout;
    if (run) {
      run.workout = status;
      if (["active", "rest", "complete"].includes(status.stage)) run.everActive = true;
    }
    repCount = data.total_reps;
    showStatus(byId("count"), String(repCount));
    if (Number.isInteger(data.sequence)) showStatus(byId("frames"), String(data.sequence + 1));
    showStatus(byId("video-time"), mediaTime.toFixed(1) + " s");
    const counting = status.stage === "active" && status.vision_ready && status.motion_ready !== false;
    const message = status.stage === "complete" ? "Rep target reached."
      : counting ? "Counting squats."
      : status.stage === "active" ? "Counting paused while PT Plus checks the view."
      : "Waiting for a clear squat view. Counting has not started.";
    if (run) showReadiness(run, status);
    showStatus(byId("guidance"), status.cue ?? "");
    let replayStatus = message;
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
        ? "Start confirmed. " + (status.vision_ready ? "Ready to count." : status.counting_status)
        : "Confirm your plan here. The replay does not use your microphone.";
      pause.hidden = !usable;
      nextSet.hidden = !active || status.sets_done + 1 >= status.sets;
      nextSet.disabled = data.paused || !status.vision_ready || !status.current_reps;
      endWorkout.hidden = !setup && !usable;
      endWorkout.disabled = data.paused;
      const finishedSet = status.stage === "rest" || status.stage === "complete";
      showStatus(byId("sets"), String(status.sets_done));
      showStatus(byId("set-reps-label"), finishedSet ? "Last set reps" : "Current set reps");
      showStatus(byId("current-reps"), String(finishedSet ? data.completed_sets.at(-1) ?? 0 : status.current_reps));
      byId("timer").textContent = Math.floor(status.elapsed / 60) + ":" + String(status.elapsed % 60).padStart(2, "0");
      if (plan && run.revision !== status.revision && setup) {
        [sets.value, target.value] = plan;
      }
      run.revision = status.revision;
      if (data.paused) replayStatus = "Replay paused.";
      else if (status.stage === "rest") replayStatus = "Resting. Start the next set when ready.";
      else if (status.stage === "stopped") replayStatus = "Workout ended.";
      else if (setup && !data.start_requested) replayStatus = status.message;
    }
    showStatus(runStatus, replayStatus);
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
      await seekFrame(video, instant, ctx.playback.signal);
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

  async function encodeBatch(ctx, first) {
    const parts = [];
    let size = 0;
    let next = first;
    while (next - first < 6 && (next + .5) * frameStep < video.duration) {
      ctx.playback.signal.throwIfAborted();
      if (!ctx.spareFrame) {
        await seekFrame(ctx.decoder, (next + .5) * frameStep, ctx.playback.signal);
        pixels.drawImage(ctx.decoder, 0, 0, canvas.width, canvas.height);
        ctx.spareFrame = await new Promise(resolve => canvas.toBlob(resolve, "image/jpeg", .70));
      }
      const jpeg = ctx.spareFrame;
      if (!jpeg || jpeg.size + 4 > batchLimit) throw Error("One video frame was too large to process.");
      if (size + jpeg.size + 4 > batchLimit) break;
      const header = new DataView(new ArrayBuffer(4));
      header.setUint32(0, jpeg.size);
      parts.push(header.buffer, jpeg);
      size += jpeg.size + 4;
      ctx.spareFrame = undefined;
      next++;
    }
    return {first, next, body: new Blob(parts, {type: frameBatchType})};
  }

  async function processAhead(ctx) {
    let batch = await encodeBatch(ctx, 0);
    while (run === ctx && batch.next > batch.first) {
      const limit = ctx.hasPlayed ? maximumLookahead : maximumStartingBuffer;
      if (!ctx.scanBeforePlayback && ctx.covered - video.currentTime >= limit) {
        await wait(40);
        continue;
      }
      const signal = AbortSignal.any([ctx.playback.signal, AbortSignal.timeout(4200)]);
      const [data, following] = await Promise.all([
        request("frame", ctx, {body: batch.body, signal, headers: {
          "Content-Type": frameBatchType, "X-PT-Sequence": String(batch.first),
          "X-PT-Frame-Time": ((batch.first + .5) * frameStep).toFixed(3),
        }}).then(reply => reply.json()),
        encodeBatch(ctx, batch.next),
      ]);
      if (run !== ctx) return;
      if (data.frames?.length !== batch.next - batch.first || !data.frames.every((row, i) =>
          row.sequence === i + batch.first && Number.isInteger(row.total_reps))) {
        throw Error("Unexpected replay batch response.");
      }
      ctx.buffer.push(...data.frames);
      if (!ctx.hasPlayed) {
        const latest = data.frames.at(-1).workout;
        showReadiness(ctx, latest);
        if (ctx.scanBeforePlayback) {
          const percent = Math.min(100, Math.round(100 * batch.next * frameStep / video.duration));
          showStatus(runStatus, `Preparing replay… ${percent}%`);
        }
      }
      ctx.covered = batch.next * frameStep;
      ctx.lastDelivery = performance.now();
      ctx.firstDelivery ??= {at: ctx.lastDelivery, covered: ctx.covered};
      batch = following;
    }
    ctx.scanned = true;
  }

  async function playTimedReplay(ctx) {
    const scale = Math.min(1, 480 / Math.max(video.videoWidth, video.videoHeight));
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    ctx.decoder = document.createElement("video");
    Object.assign(ctx.decoder, {hidden: true, muted: true, playsInline: true, preload: "auto", src: objectURL});
    document.body.append(ctx.decoder);
    // WebKit needs an explicit load before seeking its first paused frame.
    ctx.decoder.load();
    ctx.buffer = [];
    ctx.covered = 0;
    ctx.scanBeforePlayback = video.duration <= shortClipSeconds;
    showStatus(runStatus, "Preparing replay. Checking the opening frames…");
    const processing = processAhead(ctx).catch(error => { ctx.scanError = error; });
    video.playbackRate = 1;
    while (run === ctx) {
      if (ctx.scanError) throw ctx.scanError;
      const instant = video.currentTime;
      while (ctx.buffer.length && (video.ended || (ctx.buffer[0].sequence + .5) * frameStep <= instant)) {
        const row = ctx.buffer.shift();
        render(row, instant);
        for (const event of row.events ?? []) {
          if (event.kind === "count") queueCount(ctx, event);
        }
      }
      if (video.ended) break;
      const runway = ctx.covered - instant;
      if (!video.paused && !ctx.scanned && runway <= .12) {
        video.pause();
        runStatus.textContent = "Waiting for the next pose checks…";
      } else if (video.paused) {
        let required = startingBuffer;
        if (!ctx.hasPlayed && ctx.firstDelivery && ctx.lastDelivery > ctx.firstDelivery.at) {
          const rate = (ctx.covered - ctx.firstDelivery.covered) * 1000 / (ctx.lastDelivery - ctx.firstDelivery.at);
          required = Math.min(maximumStartingBuffer, Math.max(required, video.duration * (1 - rate) + .9));
        }
        if (ctx.scanned || (!ctx.scanBeforePlayback && runway >= required - .001)) {
          ctx.hasPlayed = true;
          await video.play();
        }
      }
      await wait(16);
    }
    if (run === ctx) await processing;
  }

  function preloadCount(ctx, number) {
    if (number > ctx.countTarget) return Promise.resolve();
    const previous = ctx.countBank.get(number);
    if (previous) return previous;
    const loaded = ctx.preloadTail.then(async () => {
      if (run !== ctx) return;
      const signal = AbortSignal.any([ctx.playback.signal, AbortSignal.timeout(4200)]);
      const response = await request("voice-cue", ctx, {body: "count:" + number, signal});
      const raw = await response.arrayBuffer();
      const buffer = await ctx.audio.decodeAudioData(raw);
      if (run === ctx) {
        retryAudio.hidden = true;
        voiceStatus.textContent = "Spoken counts are ready.";
      }
      return buffer;
    }).catch(() => {
      ctx.countBank.delete(number);
      if (run === ctx) {
        retryAudio.hidden = false;
        voiceStatus.textContent = "Spoken counts are unavailable. The on-screen count can continue.";
      }
    });
    ctx.countBank.set(number, loaded);
    ctx.preloadTail = loaded;
    return loaded;
  }

  function startCountAudio(ctx, ready) {
    Promise.race([ready, wait(2000).then(() => false)]).then(canPlay => {
      if (run !== ctx) return;
      if (!canPlay) {
        retryAudio.hidden = false;
        voiceStatus.textContent = "Tap to enable spoken counts.";
        return;
      }
      ctx.countAudio = true;
      preloadCount(ctx, repCount + 1);
      preloadCount(ctx, repCount + 2);
    }).catch(() => {});
  }

  function queueCount(ctx, event) {
    const number = Number(event.text);
    if (!ctx.countAudio || !Number.isInteger(number) || number < 1 || number > ctx.countTarget) return;
    const sound = preloadCount(ctx, number);
    preloadCount(ctx, number + 2);
    ctx.countPlayback = ctx.countPlayback.then(async () => {
      if (run !== ctx) return;
      const buffer = await Promise.race([sound, wait(650).then(() => undefined)]);
      if (!buffer || run !== ctx) return;
      const source = ctx.audio.createBufferSource();
      ctx.sound = source;
      source.buffer = buffer;
      source.connect(ctx.audio.destination);
      try {
        await new Promise(resolve => {
          source.onended = resolve;
          source.start();
          window.ptCaptions?.show(event.id, event.text);
        });
      } finally {
        if (ctx.sound === source) ctx.sound = undefined;
        window.ptCaptions?.clear(event.id);
      }
    }).catch(() => {});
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

  async function finish(ctx, message, {sessionExpired = false, keepSource = sessionExpired} = {}) {
    if (run !== ctx) return;
    run = undefined;
    ctx.pending?.abort();
    ctx.playback.abort();
    if (ctx.decoder) {
      ctx.decoder.removeAttribute("src");
      ctx.decoder.load();
      ctx.decoder.remove();
    }
    const count = repCount;
    const frames = byId("frames").textContent;
    if (ctx.sound) {
      try { ctx.sound.stop(); } catch {}
    }
    window.ptCaptions?.clear();
    ctx.audio?.close().catch(() => {});
    retryAudio.hidden = true;
    if (keepSource) {
      video.pause();
      video.currentTime = 0;
    } else {
      clearSource();
      if (file) file.value = "";
    }
    toggleRunning(false);
    sourceStatus.textContent = keepSource ? selected.name + " is ready." : publicReplay
      ? "Paste a video link to run another test." : "Choose a video to run another test.";
    runStatus.textContent = message + " " + count + (count === 1 ? " rep" : " reps") + ", " + frames + " frames.";
    showStatus(countState, !ctx.everActive && !sessionExpired ? (ctx.readinessNote ?? "") : "");
    if (ctx.lease && !sessionExpired) await request("close", ctx).catch(() => {});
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
    const ctx = {full: full.checked, key: replaySession.content, playback: new AbortController(), countTarget: reps,
      countBank: new Map(), preloadTail: Promise.resolve(), countPlayback: Promise.resolve()};
    for (const id of ["set-measure", "set-reps-measure", "timer-measure"]) byId(id).hidden = !ctx.full;
    run = ctx;
    sequence = repCount = 0;
    byId("replay-count").hidden = false;
    byId("count").textContent = "0";
    byId("frames").textContent = "0";
    showStatus(byId("sets"), "0");
    showStatus(byId("set-reps-label"), "Current set reps");
    showStatus(byId("current-reps"), "0");
    showStatus(byId("timer"), "0:00");
    byId("video-time").textContent = "0.0 s";
    byId("guidance").textContent = "";
    showStatus(countState, "");
    voiceStatus.textContent = "";
    retryAudio.hidden = true;
    toggleRunning(true);
    runStatus.textContent = "Opening a private test session…";
    const audioReady = speech.checked || ctx.full ? prepareCoachAudio(ctx) : null;
    try {
      const opened = await (await request("open", ctx, {headers: {"X-PT-Reps": String(reps), "X-PT-Sets": String(setsCount),
        "X-PT-Replay-Mode": ctx.full ? "workout" : "timed-count"}})).json();
      ctx.lease = opened.capture;
      if (run !== ctx) {
        await request("close", ctx).catch(() => {});
        return;
      }
      if (ctx.full) {
        if (audioReady) startCoachAudio(ctx, audioReady);
        await analyze(ctx);
        if (run === ctx && ctx.voiceStarted) await wait(4600);
      } else {
        if (audioReady) startCountAudio(ctx, audioReady);
        await playTimedReplay(ctx);
        if (run === ctx) await Promise.race([ctx.countPlayback, wait(1500)]);
      }
      const finalStage = ctx.workout?.stage;
      const message = ctx.full && finalStage === "complete" ? "Workout complete."
        : ctx.full && finalStage === "stopped" ? "Workout ended."
        : !ctx.everActive ? "Counting never started. The recording needs a clear squat view."
        : ctx.full ? "Video ended before the workout was complete." : "Replay finished.";
      await finish(ctx, message);
    } catch (error) {
      const unavailable = !ctx.lease && error.http === 409;
      const retryable = [409, 429, 502, 503, 504].includes(error.http)
        || error instanceof TypeError || ["AbortError", "TimeoutError"].includes(error.name);
      await finish(ctx, unavailable ? "Could not start replay. Close any other workout in this tab or try again shortly."
        : retryable ? "Replay was interrupted. Start replay again when the connection is ready."
        : error.message, {keepSource: retryable});
    }
  });

  retryAudio.addEventListener("click", () => {
    const ctx = run;
    if (!ctx) return;
    if (!ctx.full) {
      startCountAudio(ctx, prepareCoachAudio(ctx));
      return;
    }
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
  window.ptPlusPublicConnection?.onReplayExpiry(() => {
    if (run) finish(run, "Replay stopped when the session expired.", {sessionExpired: true});
    sourceRequest?.abort();
    sourceRequest = undefined;
    loadID++;
  });
  window.addEventListener("pagehide", () => {
    if (run) finish(run, "Replay closed.");
    else clearSource();
  });
})();
