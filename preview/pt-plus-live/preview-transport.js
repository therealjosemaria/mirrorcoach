(() => {
  "use strict";

  const {piOrigin, revision} = window.ptPlusPreviewConfig;
  const routes = {
    GET: new Set([
      "/api/preview-bootstrap", "/api/status", "/voice/state", "/replay/catalogue",
      "/replay/assets/marine.mp4", "/replay/assets/emily.mp4",
    ]),
    POST: new Set([
      "/squats", "/save-plan", "/begin", "/next-set", "/finish", "/new-workout",
      ...["open", "switch", "frame", "close"].map(action => "/camera/" + action),
      ...[
        "enable", "mic", "mute", "count", "request", "retry-plan", "cue", "ended", "cancel", "arm", "capture",
      ].map(action => "/voice/" + action),
      ...[
        "open", "frame", "close", "voice-enable", "voice-state", "voice-cue", "voice-ended", "voice-cancel",
        "voice-request", "voice-arm", "voice-capture", "pause", "resume", "next-set", "save-plan", "begin", "finish",
      ].map(action => "/replay/" + action),
    ]),
  };

  async function request(path, options = {}) {
    const method = options.method ?? "GET";
    if (typeof path !== "string" || !Object.hasOwn(routes, method) || !routes[method].has(path)) {
      throw new TypeError("Unrecognized PT Plus route.");
    }
    return window.fetch(piOrigin + path, {
      ...options, method, mode: "cors", credentials: "omit", redirect: "error",
      cache: "no-store", referrerPolicy: "no-referrer",
    });
  }

  let open;
  const ready = new Promise(resolve => { open = resolve; });
  window.ptPlusPreview = Object.freeze({fetch: request, ready});

  const gate = document.getElementById("preview-connect");
  const status = document.getElementById("preview-connection");
  const retry = document.getElementById("preview-retry");
  const app = document.querySelector("main[data-preview-app]");
  const ticket = /^[a-f0-9]{32}$/;

  async function bootstrap() {
    retry.hidden = true;
    status.textContent = "Checking the private connection to your Pi…";
    try {
      const response = await request("/api/preview-bootstrap", {signal: AbortSignal.timeout(6000)});
      if (!response.ok) throw new Error("Pi connection refused.");
      const connection = await response.json();
      if (connection.revision !== revision) {
        status.textContent = "This preview and the Pi are running different versions. Open the matching PT Plus preview.";
        return;
      }
      if (typeof connection.voice_session !== "string" || !ticket.test(connection.voice_session) ||
          typeof connection.replay_session !== "string" || !ticket.test(connection.replay_session)) {
        throw new Error("Pi session unavailable.");
      }
      const voice = document.querySelector('meta[name="voice-session"]');
      const replay = document.querySelector('meta[name="replay-session"]');
      if (voice) voice.content = connection.voice_session;
      if (replay) replay.content = connection.replay_session;
      app.hidden = false;
      gate.hidden = true;
      open();
    } catch {
      status.textContent = "Couldn’t reach the private PT Plus service. Check that Tailscale is connected with " +
        "the owner account. Allow local network access if prompted, then try again.";
    } finally {
      retry.hidden = gate.hidden;
    }
  }

  retry.addEventListener("click", bootstrap);
  bootstrap();
})();
