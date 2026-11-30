(() => {
  const video = document.getElementById("camera-view");
  const on = document.getElementById("camera-on");
  const off = document.getElementById("camera-off");
  const facing = document.getElementById("camera-facing");
  const label = document.getElementById("camera-status");
  const detail = document.getElementById("camera-detail");
  const main = document.querySelector("main");
  const manualCamera = main.hasAttribute("data-manual-camera");
  const countAudio = manualCamera ? window.ptLiveCount : null;
  const finished = new Set(["complete", "stopped", "refused"]);
  const canvas = document.createElement("canvas");
  const context = canvas.getContext("2d", {alpha: false});
  let stream, lease, sequence, timer, frameRequest, lastFrame, presented, pending, currentFacing, closing;
  let epoch = 0;

  function detach() {
    epoch += 1;
    countAudio?.pause();
    clearTimeout(timer);
    if (frameRequest !== undefined) video.cancelVideoFrameCallback?.(frameRequest);
    frameRequest = presented = undefined;
    if (pending) pending.abort();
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

  function stop(message) {
    detach();
    video.hidden = true;
    if (off) off.hidden = true;
    on.disabled = false;
    on.hidden = false;
    facing.disabled = false;
    label.textContent = message;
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

  async function capture(expected) {
    if (expected !== epoch || !lease) return;
    const track = stream?.getVideoTracks()[0];
    if (!track || track.muted || track.readyState !== "live") {
      stop("Camera disconnected. Workout progress is saved.");
      return;
    }
    const started = performance.now();
    try {
      const frame = video.requestVideoFrameCallback ? presented : video.currentTime;
      if (frame !== undefined && video.readyState >= 2 && video.videoWidth && frame !== lastFrame) {
        lastFrame = frame;
        const scale = Math.min(1, 480 / Math.max(video.videoWidth, video.videoHeight));
        canvas.width = Math.round(video.videoWidth * scale);
        canvas.height = Math.round(video.videoHeight * scale);
        context.drawImage(video, 0, 0, canvas.width, canvas.height);
        const jpeg = await new Promise(resolve => canvas.toBlob(resolve, "image/jpeg", .70));
        if (expected !== epoch) return;
        if (!jpeg || jpeg.size > 140000) throw Error("Image conversion failed");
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
          const text = "Pi receiving camera frames · " + (number + 1);
          if (label.textContent !== text) label.textContent = text;
          if (manualCamera && status.workout) {
            window.dispatchEvent(new CustomEvent("pt-workout-view", {detail: status.workout}));
            if (main.dataset.stage === "active" && status.workout.stage === "active") {
              for (const event of status.events ?? []) {
                if (event.kind !== "count" || !/^[1-9][0-9]*$/.test(event.text)) continue;
                const number = Number(event.text);
                if (number === status.workout.current_reps) countAudio?.count(number);
              }
            }
          }
        } finally {
          clearTimeout(deadline);
          if (pending === request) pending = undefined;
        }
      }
    } catch {
      if (expected === epoch) stop("The Pi stopped confirming frames. Enable the camera to reconnect.");
      return;
    }
    if (expected === epoch) timer = setTimeout(() => capture(expected), Math.max(0, 83 - (performance.now() - started)));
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
      if (expected === epoch) stop("Camera disconnected. Workout progress is saved.");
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
      countAudio?.reset(view.current_reps);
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
    countAudio?.reset(result.view.current_reps);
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
    label.textContent = message;
    capture(expected);
  }

  on.addEventListener("click", async () => {
    const expected = ++epoch;
    const requested = facing.value;
    on.disabled = facing.disabled = true;
    countAudio?.start();
    detail.textContent = "";
    label.textContent = "Waiting for camera permission…";
    try {
      const ready = connectCamera(requested, expected)
        .then(connected => connected && prepareLease(null, expected));
      if (!manualCamera) window.ptVoice?.startWithCamera(ready);
      const opened = await ready;
      if (!opened || expected !== epoch) return;
      if (manualCamera) {
        label.textContent = "Starting squat workout…";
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
      stop(cameraErrors[error?.name] || "Could not connect the camera to PT Plus. Check Tailscale and try again.");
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
    label.textContent = "Switching camera. Workout progress is saved.";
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
      if (expected === epoch) stop("Camera unavailable. Workout progress is saved. Enable the camera to continue.");
    }
  });

  if (manualCamera) {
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
