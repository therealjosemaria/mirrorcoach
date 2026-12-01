(() => {
  "use strict";

  const prefix = "/api/pt-plus";
  const busy = "PT Plus is busy. Try again in a moment.";
  const unavailable = "PT Plus could not connect. Check your connection and try again.";
  const changed = "The network changed. Return to the tab where this workout started.";
  const ended = "This session expired. Start a new session when you’re ready.";
  const proofStorageKey = "pt-plus-workout-resume";
  const proofFormat = /^[a-f0-9]{32}$/;
  const notice = document.getElementById("public-connection-notice");
  const status = document.getElementById("public-connection-status");
  const reload = document.getElementById("public-session-reload");
  const app = document.querySelector("main[data-preview-app]");
  status.role = "status";
  let expired = false;
  let interruptedPath;
  let generation = 0;
  let replayRecovery;
  let proof, reconnecting, networkVersion = 0;
  try {
    const stored = window.sessionStorage?.getItem(proofStorageKey);
    if (proofFormat.test(stored ?? "")) proof = stored;
  } catch {}

  function remember(value) {
    proof = value;
    try {
      if (value) window.sessionStorage?.setItem(proofStorageKey, value);
      else window.sessionStorage?.removeItem(proofStorageKey);
    } catch {}
  }

  function send(path, options = {}) {
    // WebKit can omit the workout origin on POST when the policy is no-referrer.
    return window.fetch(prefix + path, {
      ...options, mode: "same-origin", credentials: "same-origin", redirect: "error",
      cache: "no-store", referrerPolicy: "same-origin",
    });
  }

  function announce(text) {
    if (status.textContent !== text) status.textContent = text;
    notice.hidden = !text;
  }

  function expire() {
    if (expired) return;
    expired = true;
    generation++;
    remember(undefined);
    window.dispatchEvent(new Event("pt-session-expired"));
    window.dispatchEvent(new Event("pt-camera-stop-request"));
    app.inert = true;
    if (app.hasAttribute("data-manual-camera")) {
      window.location.reload();
      return;
    }
    const replay = document.getElementById("stop");
    if (replayRecovery) replayRecovery();
    else if (replay && !replay.disabled) replay.click();
    reload.hidden = false;
    announce(replayRecovery ? "This session expired. Start a new session to replay from the beginning. Your selection and settings stay in this tab." : ended);
    reload.focus?.();
  }

  function sessionRequest(signal, key) {
    return send("/sessions", {method: "POST", body: "", signal,
      headers: key ? {"X-Voice-Session": key} : undefined});
  }

  async function resumeRequest(signal, key) {
    const reply = await sessionRequest(signal, key);
    if (reply.status !== 409) return reply;
    await new Promise(resolve => setTimeout(resolve, 250));
    return sessionRequest(signal, key);
  }

  function reconnect() {
    if (reconnecting) return reconnecting;
    const key = proof;
    reconnecting = (async () => {
      const signal = AbortSignal.timeout(6000);
      const reply = await resumeRequest(signal, key);
      if (reply.status === 401) return false;
      if (!reply.ok) throw new Error(unavailable);
      const session = await reply.json();
      if (session.revision !== window.ptPlusPreviewConfig.revision ||
          session.voice_session !== key) throw new Error(unavailable);
      networkVersion++;
      announce("");
      return true;
    })().finally(() => { reconnecting = undefined; });
    return reconnecting;
  }

  async function request(path, options) {
    if (expired) throw new Error(ended);
    const sent = generation;
    const network = networkVersion;
    let response;
    try {
      response = await send(path, options);
      if (sent === generation && response.status === 401 && proof &&
          (network !== networkVersion || await reconnect())) {
        // The gateway/Pi returned 401 before dispatch. Retry only that
        // rejected request, never a POST whose transport outcome is unknown.
        options.signal?.throwIfAborted();
        if (sent !== generation) throw new Error(ended);
        response = await send(path, options);
        // The route can change again between rejoining and the retried
        // request. Only a rejected proof means the saved session is gone.
        if (response.status === 401) throw new Error(unavailable);
      }
    } catch (error) {
      if (!expired && !options.signal?.aborted) announce(unavailable);
      throw error;
    }
    if (sent !== generation) throw new Error(ended);
    if ([401, 410].includes(response.status)) expire();
    if (expired) throw new Error(ended);
    if ([429, 503].includes(response.status)) {
      interruptedPath = path;
      announce(response.status === 429 ? busy : unavailable);
    } else if (response.ok && path === interruptedPath) {
      interruptedPath = undefined;
      announce("");
    }
    return response;
  }

  async function sessionProblem(response) {
    if (response?.status !== 429) return response?.status === 409 ? changed : unavailable;
    const problem = await response.json().catch(() => null);
    const retry = Number(response.headers.get("Retry-After"));
    const message = typeof problem?.message === "string" ? problem.message : busy;
    return Number.isInteger(retry) && retry > 0
      ? message + ` Try again in about ${retry} seconds.`
      : message;
  }

  async function renewReplay() {
    if (!expired || reload.disabled) return;
    reload.disabled = true;
    announce("Starting a new replay session…");
    try {
      const response = await bootstrap(AbortSignal.timeout(6000));
      if (!response.ok) {
        announce((await sessionProblem(response)) + " Your selection is still in this tab.");
        return;
      }
      const session = await response.json();
      const key = document.querySelector('meta[name="replay-session"]');
      if (session.revision !== window.ptPlusPreviewConfig.revision) {
        announce("PT Plus was updated. Reload this page to reconnect, then paste the video link again.");
        return;
      }
      if (typeof session.replay_session !== "string" || !/^[a-f0-9]{32}$/.test(session.replay_session) ||
          session.replay_session === key.content) {
        throw Error(ended);
      }
      key.content = session.replay_session;
      expired = false;
      interruptedPath = undefined;
      app.inert = false;
      reload.hidden = true;
      if (!document.getElementById("start").disabled) {
        announce("Ready. Select Start replay to begin again.");
        document.getElementById("start").focus();
      } else {
        announce("Ready. Paste a video link to start replay.");
        document.getElementById("source-link").focus();
      }
    } catch {
      announce(unavailable + " Your selection is still in this tab.");
    } finally {
      reload.disabled = false;
    }
  }

  async function bootstrap(signal) {
    let response = await (proof ? resumeRequest(signal, proof) : sessionRequest(signal));
    if (proof && response.status === 401) {
      remember(undefined);
      window.dispatchEvent(new Event("pt-session-expired"));
      response = await sessionRequest(signal);
    }
    if (response.ok) {
      const session = await response.clone().json();
      if (session.revision === window.ptPlusPreviewConfig.revision &&
          typeof session.voice_session === "string" && proofFormat.test(session.voice_session)) {
        remember(session.voice_session);
      }
    }
    return response;
  }
  reload?.addEventListener("click", () => replayRecovery ? renewReplay() : window.location.reload());
  window.ptPlusPublicConnection = Object.freeze({
    starting: "Connecting to PT Plus…",
    revisionMismatch: "PT Plus was updated. Reload this page to reconnect.",
    unavailable: sessionProblem,
    bootstrap,
    onReplayExpiry: onExpiry => { replayRecovery = onExpiry; },
    request,
  });
})();
