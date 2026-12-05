(() => {
  const video = document.getElementById("camera-view");
  const on = document.getElementById("camera-on");
  const off = document.getElementById("camera-off");
  const facing = document.getElementById("camera-facing");
  const label = document.getElementById("camera-status");
  const detail = document.getElementById("camera-detail");
  const poseToggle = document.getElementById("show-pose-landmarks");
  const poseCanvas = document.getElementById("pose-landmarks");
  const poseContext = poseCanvas?.getContext("2d");
  const main = document.querySelector("main");
  const manualCamera = main.hasAttribute("data-manual-camera");
  const countAudio = manualCamera ? window.ptLiveCount : null;
  const correctionComponents = {
    "Place your feet about shoulder-width apart.": "stance",
    "As you lower, move your hips back.": "hips",
    "As you squat, lift your chest and keep it facing forward.": "torso",
  };
  const finished = new Set(["complete", "stopped", "refused"]);
  const frameInterval = 1000 / 12;
  const batchType = "application/vnd.ptplus.live-frames";
  const maxWireBytes = 140000;
  const maxQueuedFrames = 3;
  const maxQueueAge = 400;
  const previewFreshnessMs = 1000;
  const poseFreshnessMs = 850;
  // MediaPipe indices for shoulders, arms, torso, legs and feet.
  const poseEdges = [[11, 12], [11, 13], [13, 15], [12, 14], [14, 16], [11, 23], [12, 24], [23, 24],
    [23, 25], [25, 27], [27, 29], [29, 31], [24, 26], [26, 28], [28, 30], [30, 32]];
  const cameraLost = "Camera disconnected. Workout progress is saved.";
  const canvas = document.createElement("canvas");
  const context = canvas.getContext("2d", {alpha: false});
  let stream, lease, sequence, timer, frameRequest, lastFrame, presented, pending, currentFacing, closing;
  let epoch = 0, samplingStart;
  let readinessTimer;
  let poseTimer, poseVersion = 0;
  const liveQueue = [];

  function clearPose() {
    clearTimeout(poseTimer);
    if (poseCanvas) poseCanvas.hidden = true;
  }

  function showPose(landmarks, capturedAt) {
    const remaining = poseFreshnessMs - (performance.now() - capturedAt);
    if (!poseContext || !Array.isArray(landmarks) || landmarks.length !== 33 || remaining <= 0 || video.hidden) {
      clearPose();
      return;
    }
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    const width = Math.round(video.clientWidth * ratio);
    const height = Math.round(video.clientHeight * ratio);
    if (!width || !height || !video.videoWidth || !video.videoHeight) {
      clearPose();
      return;
    }
    // The video uses object-fit: contain. Map normalized points to its picture, excluding the letterbox.
    const scale = Math.min(width / video.videoWidth, height / video.videoHeight);
    const imageWidth = video.videoWidth * scale;
    const imageHeight = video.videoHeight * scale;
    const left = (width - imageWidth) / 2;
    const top = (height - imageHeight) / 2;
    const points = landmarks.map(point => Array.isArray(point) && point.length === 2
      && point.every(value => Number.isFinite(value) && value >= 0 && value <= 1)
      ? [left + point[0] * imageWidth, top + point[1] * imageHeight] : null);
    const edges = poseEdges.filter(([from, to]) => points[from] && points[to]);
    if (!edges.length) {
      clearPose();
      return;
    }
    if (poseCanvas.width !== width) poseCanvas.width = width;
    if (poseCanvas.height !== height) poseCanvas.height = height;
    poseContext.clearRect(0, 0, width, height);
    poseContext.beginPath();
    for (const [from, to] of edges) {
      poseContext.moveTo(...points[from]);
      poseContext.lineTo(...points[to]);
    }
    poseContext.lineCap = "round";
    poseContext.lineWidth = 5 * ratio;
    poseContext.strokeStyle = "#102331";
    poseContext.stroke();
    poseContext.lineWidth = 2 * ratio;
    poseContext.strokeStyle = "#73ecff";
    poseContext.stroke();
    poseCanvas.hidden = false;
    clearTimeout(poseTimer);
    poseTimer = setTimeout(clearPose, remaining);
  }

  function detach() {
    epoch += 1;
    countAudio?.pause();
    clearTimeout(timer);
    clearTimeout(readinessTimer);
    clearPose();
    if (frameRequest !== undefined) video.cancelVideoFrameCallback?.(frameRequest);
    frameRequest = presented = undefined;
    liveQueue.length = 0;
    pending?.abort();
    pending = undefined;
    stream?.getTracks().forEach(track => track.stop());
    stream = undefined;
    video.srcObject = null;
  }

  function closeLease(capture) {
    if (!capture) return;
    closing = fetch("/camera/close", {
      method: "POST", headers: {"X-PT-Capture": capture}, body: "", keepalive: true,
      signal: AbortSignal.timeout(2200),
    }).catch(() => {});
  }

  function updateStartButton() {
    if (!manualCamera) return;
    const stage = main.dataset.stage;
    on.hidden = Boolean(currentFacing) || finished.has(stage);
    on.textContent = stage === "active" ? "Resume camera" : "Begin squat workout";
  }

  function showCameraStatus(message, readiness = "") {
    if (label.textContent !== message) label.textContent = message;
    if (manualCamera && label.dataset.readiness !== readiness) label.dataset.readiness = readiness;
  }

  function showLiveReadiness(view) {
    clearTimeout(readinessTimer);
    if (view.stage === "active" && view.count_ready && view.motion_ready) {
      showCameraStatus("Ready to squat", "green");
      readinessTimer = setTimeout(() => showCameraStatus("Waiting for fresh camera frames.", "amber"), previewFreshnessMs);
    } else {
      const message = view.motion_ready ? "Stand upright to start counting."
        : "Get into view and stand upright so PT Plus can count.";
      showCameraStatus(message, "amber");
    }
  }

  function stop(message, failed = false) {
    detach();
    video.hidden = true;
    if (off) off.hidden = true;
    on.disabled = false;
    on.hidden = false;
    facing.disabled = false;
    showCameraStatus(message, failed ? "red" : "");
    closeLease(lease);
    lease = currentFacing = undefined;
    updateStartButton();
    window.dispatchEvent(new Event("pt-camera-stop"));
  }

  function observeFrame(expected) {
    frameRequest = video.requestVideoFrameCallback((_, metadata) => {
      if (expected !== epoch) return;
      presented = metadata.presentedFrames;
      observeFrame(expected);
    });
  }

  function liveTrack() {
    const track = stream?.getVideoTracks()[0];
    return track && !track.muted && track.readyState === "live";
  }

  function encodePresentedFrame() {
    const frame = video.requestVideoFrameCallback ? presented : video.currentTime;
    if (frame === undefined || video.readyState < 2 || !video.videoWidth || frame === lastFrame) return;
    lastFrame = frame;
    const scale = Math.min(1, 480 / Math.max(video.videoWidth, video.videoHeight));
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    return new Promise(resolve => canvas.toBlob(resolve, "image/jpeg", .70));
  }

  function showFramesReceived(last) {
    const text = "Pi receiving camera frames · " + (last + 1);
    if (label.textContent !== text) label.textContent = text;
  }

  async function captureGuided(expected) {
    if (expected !== epoch || !lease) return;
    if (!liveTrack()) {
      stop(cameraLost);
      return;
    }
    const started = performance.now();
    try {
      const encoding = encodePresentedFrame();
      if (encoding) {
        const jpeg = await encoding;
        if (expected !== epoch) return;
        if (!jpeg || jpeg.size > maxWireBytes) throw Error("Image conversion failed");
        const number = sequence++;
        const request = new AbortController();
        pending = request;
        const deadline = setTimeout(() => request.abort(), 1700);
        try {
          const response = await fetch("/camera/frame", {
            method: "POST", body: jpeg, signal: request.signal,
            headers: {"Content-Type": "image/jpeg", "X-PT-Capture": lease,
                      "X-PT-Sequence": String(number), "X-PT-Frame-Time": (started / 1000).toFixed(3)},
          });
          if (!response.ok) throw Error("Frame rejected");
          const status = await response.json();
          if (expected !== epoch) return;
          if (status.sequence !== number) throw Error("Stale frame");
          showFramesReceived(number);
        } finally {
          clearTimeout(deadline);
          if (pending === request) pending = undefined;
        }
      }
    } catch {
      if (expected === epoch) stop("The Pi stopped confirming frames. Enable the camera to reconnect.");
      return;
    }
    if (expected === epoch) timer = setTimeout(() => captureGuided(expected), Math.max(0, 83 - (performance.now() - started)));
  }

  function discardStaleLiveFrames(now) {
    while (liveQueue.length && now - liveQueue[0].captured > maxQueueAge) liveQueue.shift();
  }

  async function sampleLive(expected) {
    if (expected !== epoch || !lease) return;
    if (!liveTrack()) {
      stop(cameraLost, true);
      return;
    }
    const started = performance.now();
    discardStaleLiveFrames(started);
    try {
      const encoding = encodePresentedFrame();
      if (encoding) {
        const jpeg = await encoding;
        if (expected !== epoch) return;
        if (!jpeg || !jpeg.size || jpeg.size + 8 > maxWireBytes) throw Error("Image conversion failed");
        liveQueue.push({captured: started, jpeg});
        if (liveQueue.length > maxQueuedFrames) liveQueue.shift();
        void flushLive(expected);
      }
    } catch {
      if (expected === epoch) stop("The browser could not read fresh camera frames. Tap Resume camera.", true);
      return;
    }
    if (expected === epoch) {
      timer = setTimeout(() => sampleLive(expected), Math.max(0, frameInterval - (performance.now() - started)));
    }
  }

  function validLiveRow(row, expectedSequence) {
    const view = row?.workout;
    return row?.sequence === expectedSequence && typeof view?.stage === "string"
      && Number.isInteger(view.revision) && Number.isSafeInteger(view.current_reps) && view.current_reps >= 0
      && Array.isArray(view.checks) && Array.isArray(row.events)
      && row.events.every(event => typeof event?.kind === "string" && typeof event.text === "string");
  }

  function publishLive(row, expected) {
    const view = row.workout;
    window.dispatchEvent(new CustomEvent("pt-workout-view", {detail: view}));
    if (expected !== epoch || main.dataset.stage !== "active" || view.stage !== "active") return;
    // Logging is observational only: it never changes cue eligibility or audio.
    try { window.ptCoachingLog?.observe(row); } catch {}
    countAudio?.observeReps?.(Number.isSafeInteger(view.total_reps) ? view.total_reps : view.current_reps);
    for (const event of row.events) {
      if (event.kind === "correction") {
        continue;
      }
      if (event.kind !== "count" || !/^[1-9][0-9]*$/.test(event.text)) continue;
      const number = Number(event.text);
      if (number === view.current_reps) countAudio?.count(number);
    }
  }

  // Evaluate the whole batch before offering speech: a later explicit
  // clearance invalidates older cues even if visibility then becomes unknown.
  function batchCorrections(frames, captureTimes, now) {
    const cleared = {}, clearedAt = {}, effective = {}, candidates = new Map();
    const total = row => Number.isSafeInteger(row.workout.total_reps)
      ? row.workout.total_reps : row.workout.current_reps;
    const latestTotal = total(frames.at(-1));
    for (const [index, row] of frames.entries()) {
      if (row.workout.stage !== "active" || now - captureTimes[index] > 1000) continue;
      const currentRep = total(row) === latestTotal;
      const evidence = row.correction_evidence || {};
      for (const component of ["stance", "hips", "torso"]) {
        if (evidence[component] === "cleared") {
          cleared[component] = "cleared";
          clearedAt[component] = total(row);
          effective[component] = "cleared";
          candidates.delete(component);
        } else if (currentRep && evidence[component] === "warranted") {
          effective[component] = "warranted";
        }
      }
      for (const event of row.events) {
        if (event.kind !== "correction" || !currentRep) continue;
        const component = correctionComponents[event.text];
        if (!component || evidence[component] === "cleared") continue;
        effective[component] = "warranted";
        candidates.set(component, event.text);
      }
    }
    return {cleared, clearedAt, effective, candidates};
  }

  async function flushLive(expected) {
    if (expected !== epoch || pending || !lease) return;
    discardStaleLiveFrames(performance.now());
    if (!liveQueue.length) return;

    const request = new AbortController();
    pending = request;
    const deadline = setTimeout(() => request.abort(), 1700);
    try {
      const parts = [];
      let wireBytes = 0;
      let frameCount = 0;
      let latestCapture;
      const captureTimes = [];
      while (liveQueue.length) {
        const {captured, jpeg} = liveQueue[0];
        const nextBytes = wireBytes + jpeg.size + 8;
        if (nextBytes > maxWireBytes) break;
        liveQueue.shift();
        const header = new DataView(new ArrayBuffer(8));
        header.setUint32(0, Math.round(captured - samplingStart));
        header.setUint32(4, jpeg.size);
        parts.push(header.buffer, jpeg);
        wireBytes = nextBytes;
        frameCount += 1;
        latestCapture = captured;
        captureTimes.push(captured);
      }
      const first = sequence;
      sequence += frameCount;
      const requestedPoseVersion = poseToggle?.checked && poseContext ? poseVersion : null;
      const headers = {"Content-Type": batchType, "X-PT-Capture": lease, "X-PT-Sequence": String(first)};
      if (requestedPoseVersion !== null) headers["X-PT-Landmarks"] = "1";
      const response = await fetch("/camera/frame", {
        method: "POST", body: new Blob(parts, {type: batchType}), signal: request.signal,
        headers,
      });
      if (!response.ok) throw Error("Frame batch rejected");
      const {frames} = await response.json();
      if (expected !== epoch) return;
      if (!Array.isArray(frames) || frames.length !== frameCount
          || !frames.every((row, index) => validLiveRow(row, first + index))) {
        throw Error("Invalid camera frame receipt");
      }
      showLiveReadiness(frames.at(-1).workout);
      let corrections;
      if (performance.now() - latestCapture <= 1000) {
        countAudio?.observeReps?.(Number.isSafeInteger(frames.at(-1).workout.total_reps)
          ? frames.at(-1).workout.total_reps : frames.at(-1).workout.current_reps);
        corrections = batchCorrections(frames, captureTimes, performance.now());
        countAudio?.observeCorrectionEvidence?.(corrections.cleared, corrections.clearedAt);
        countAudio?.observeCorrectionEvidence?.(corrections.effective);
      }
      for (const row of frames) {
        if (expected !== epoch) return;
        publishLive(row, expected);
      }
      if (expected === epoch && main.dataset.stage === "active" && frames.at(-1).workout.stage === "active") {
        for (const text of corrections?.candidates.values() || []) countAudio?.correction?.(text);
      }
      if (expected === epoch && poseToggle?.checked && requestedPoseVersion === poseVersion) {
        try { showPose(frames.at(-1).landmarks, latestCapture); } catch { clearPose(); }
      }
    } catch {
      // A failed request may already have reached the Pi. The next lease resumes the confirmed count.
      if (expected === epoch) stop("The camera connection was interrupted. Tap Resume camera.", true);
    } finally {
      clearTimeout(deadline);
      if (pending === request) pending = undefined;
      void flushLive(expected);
    }
  }

  async function connectCamera(requested, expected) {
    const media = navigator.mediaDevices;
    if (!window.isSecureContext || !media?.getUserMedia) {
      throw new DOMException("Open the live workout over HTTPS to use your camera", "SecurityError");
    }
    const direction = requested === "default" ? null : requested;
    if (direction && !media.getSupportedConstraints?.()?.facingMode) {
      throw new DOMException("Camera direction is unavailable", "OverconstrainedError");
    }
    const constraints = {width: {ideal: 640}, height: {ideal: 480}};
    if (direction) constraints.facingMode = {exact: direction};
    const candidate = await media.getUserMedia({video: constraints, audio: false});
    if (expected !== epoch) {
      candidate.getTracks().forEach(track => track.stop());
      return false;
    }
    const track = candidate.getVideoTracks()[0];
    const reported = track?.getSettings().facingMode;
    if (!track || direction && reported && reported !== direction) {
      candidate.getTracks().forEach(item => item.stop());
      throw new DOMException("Unexpected camera direction", "OverconstrainedError");
    }
    stream = candidate;
    const disconnect = () => {
      if (expected === epoch) stop(cameraLost, true);
    };
    track.addEventListener("ended", disconnect, {once: true});
    track.addEventListener("mute", disconnect, {once: true});
    video.srcObject = stream;
    video.hidden = false;
    await video.play();
    return expected === epoch;
  }

  async function prepareLease(previous, expected) {
    if (!previous) {
      await closing;
      if (expected !== epoch) return false;
    }
    const reply = await fetch(previous ? "/camera/switch" : "/camera/open", {
      method: "POST", body: "", headers: previous ? {"X-PT-Capture": previous} : {},
    });
    if (!reply.ok) throw Error("Pi could not begin a camera capture");
    const result = await reply.json();
    if (expected !== epoch) {
      closeLease(result.capture);
      return false;
    }
    lease = result.capture;
    if (result.workout) window.dispatchEvent(new CustomEvent("pt-workout-view", {detail: result.workout}));
    return result;
  }

  async function beginSquats(view, expected) {
    if (view?.stage === "active") {
      countAudio?.reset(view.current_reps, false, view.total_reps ?? view.current_reps, view.workout_id);
      return true;
    }
    const reply = await fetch("/begin", {
      method: "POST", body: new URLSearchParams({ticket: view?.ticket ?? ""}).toString(),
      headers: {"Content-Type": "application/x-www-form-urlencoded"}, signal: AbortSignal.timeout(5000),
    });
    const result = await reply.json();
    if (expected !== epoch) return false;
    if (!reply.ok || result.view?.stage !== "active") {
      throw new Error("PT Plus could not begin the squat workout. Try again.");
    }
    window.dispatchEvent(new CustomEvent("pt-workout-view", {detail: result.view}));
    countAudio?.reset(result.view.current_reps, true, result.view.total_reps ?? result.view.current_reps,
      result.view.workout_id);
    return true;
  }

  function resume(requested, expected, message) {
    currentFacing = facing.value = requested;
    sequence = 0;
    lastFrame = presented = undefined;
    if (video.requestVideoFrameCallback) observeFrame(expected);
    on.hidden = true;
    if (off) off.hidden = false;
    facing.disabled = false;
    showCameraStatus(message, "amber");
    if (manualCamera) {
      countAudio?.cameraReady();
      samplingStart = performance.now();
      void sampleLive(expected);
    } else {
      void captureGuided(expected);
    }
  }

  on.addEventListener("click", async () => {
    const expected = ++epoch;
    const requested = facing.value;
    on.disabled = facing.disabled = true;
    countAudio?.start();
    detail.textContent = "";
    showCameraStatus("Waiting for camera permission…", "amber");
    try {
      const ready = connectCamera(requested, expected)
        .then(connected => connected && prepareLease(null, expected));
      if (!manualCamera) window.ptVoice?.startWithCamera(ready);
      const opened = await ready;
      if (!opened || expected !== epoch) return;
      if (manualCamera) {
        showCameraStatus("Starting squat workout…", "amber");
        if (!(await beginSquats(opened.workout, expected)) || expected !== epoch) return;
      }
      resume(requested, expected, "Camera on. Checking for fresh frames…");
    } catch (error) {
      if (expected !== epoch) return;
      const cameraErrors = {
        NotAllowedError: manualCamera ? `Allow camera access, then tap ${on.textContent} again.`
          : "Allow camera access, then tap Enable camera and microphone again.",
        OverconstrainedError: "The selected camera direction is unavailable. Try Default camera.",
        NotFoundError: "No matching camera was found. Choose Default camera and check that a camera is connected.",
        NotReadableError: "Your browser could not start the camera. Check whether another app is using it.",
        SecurityError: "Open the private Live camera link over HTTPS to enable the camera.",
      };
      const fallback = manualCamera ? "Could not connect the camera to PT Plus. Try again."
        : "Could not connect the camera to PT Plus. Check Tailscale and try again.";
      stop(cameraErrors[error?.name] || fallback, true);
    }
  });

  facing.addEventListener("change", async () => {
    if (!stream || !lease || facing.value === currentFacing) return;
    const requested = facing.value;
    const previous = currentFacing;
    const previousLease = lease;
    facing.disabled = true;
    detail.textContent = "";
    detach();
    const expected = epoch;
    showCameraStatus("Switching camera. Workout progress is saved.", "amber");
    try {
      if (!(await prepareLease(previousLease, expected))) return;
      try {
        if (!(await connectCamera(requested, expected))) return;
        resume(requested, expected, "Camera switched. Checking for fresh frames…");
      } catch {
        if (expected !== epoch) return;
        stream?.getTracks().forEach(track => track.stop());
        if (!(await connectCamera(previous, expected))) return;
        detail.textContent = "That camera was unavailable. The original camera is back.";
        resume(previous, expected, "The other camera was unavailable. Original camera restored.");
      }
    } catch {
      if (expected === epoch) stop("Camera unavailable. Workout progress is saved. Enable the camera to continue.", true);
    }
  });

  if (manualCamera) {
    if (poseToggle) {
      poseToggle.checked = false;
      poseToggle.addEventListener("change", () => {
        poseVersion += 1;
        clearPose();
      });
      window.addEventListener("resize", clearPose);
    }
    window.addEventListener("pt-squat-stage", () => {
      if (finished.has(main.dataset.stage) && (stream || lease)) stop("Workout finished. Camera off.");
      updateStartButton();
    });
    updateStartButton();
  }
  off?.addEventListener("click", () => stop("Camera off. Counts stay on the Pi."));
  window.addEventListener("pt-camera-stop-request", () => stop("Camera off."));
  window.addEventListener("pagehide", () => stop("Camera off."));
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) return;
    const instructions = manualCamera && main.dataset.stage === "active"
      ? "Camera off. Tap Resume camera to continue." : "Camera off. Enable it again when you return.";
    stop(instructions);
  });
})();
