(() => {
  "use strict";

  const {piOrigin, revision} = window.ptPlusPreviewConfig;
  const connection = window.ptPlusPublicConnection;
  const privateUnavailable = "Couldn’t reach the private PT Plus service. Check that Tailscale is connected with " +
    "the owner account. Allow local network access if prompted, then try again.";
  const routes = {
    GET: new Set([
      ...(connection ? [] : ["/api/preview-bootstrap"]), "/api/status", "/voice/state", "/replay/catalogue",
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
    if (connection) return connection.request(path, {...options, method});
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
    status.textContent = connection?.starting ?? "Checking the private connection to your Pi…";
    try {
      const signal = AbortSignal.timeout(6000);
      const response = await (connection ? connection.bootstrap(signal) : request("/api/preview-bootstrap", {signal}));
      if (!response.ok) {
        status.textContent = (await connection?.unavailable(response)) ?? privateUnavailable;
        return;
      }
      const session = await response.json();
      if (session.revision !== revision) {
        status.textContent = connection?.revisionMismatch ??
          "This preview and the Pi are running different versions. Open the matching PT Plus preview.";
        return;
      }
      if (typeof session.voice_session !== "string" || !ticket.test(session.voice_session) ||
          typeof session.replay_session !== "string" || !ticket.test(session.replay_session)) {
        throw new Error("Pi session unavailable.");
      }
      const voice = document.querySelector('meta[name="voice-session"]');
      const replay = document.querySelector('meta[name="replay-session"]');
      if (voice) voice.content = session.voice_session;
      if (replay) replay.content = session.replay_session;
      app.hidden = false;
      gate.hidden = true;
      open();
    } catch {
      status.textContent = (await connection?.unavailable()) ?? privateUnavailable;
    } finally {
      retry.hidden = gate.hidden;
    }
  }

  retry.addEventListener("click", bootstrap);
  bootstrap();
})();
