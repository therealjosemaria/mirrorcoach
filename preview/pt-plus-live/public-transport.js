(() => {
  "use strict";

  const prefix = "/api/pt-plus";
  const busy = "PT Plus is busy. Try again in a moment.";
  const unavailable = "PT Plus could not connect. Check your connection and try again.";
  const ended = "This session expired. Start a new session when you’re ready.";
  const cataloguePaths = new Set(["/replay/assets/marine.mp4", "/replay/assets/emily.mp4"]);
  const notice = document.getElementById("public-connection-notice");
  const status = document.getElementById("public-connection-status");
  const reload = document.getElementById("public-session-reload");
  const app = document.querySelector("main[data-preview-app]");
  let expired = false;
  let interruptedPath;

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
    // Stop local media using the workout's normal controls before leaving its last view visible.
    document.getElementById("camera-off")?.click();
    const replay = document.getElementById("stop");
    if (replay && !replay.disabled) replay.click();
    app.inert = true;
    reload.hidden = false;
    announce(ended);
  }

  async function request(path, options) {
    if (expired) throw new Error(ended);
    const response = await send(path, options);
    if ([401, 410].includes(response.status)) expire();
    if (expired) throw new Error(ended);
    if ([429, 503].includes(response.status)) {
      interruptedPath = path;
      announce(response.status === 429 ? busy : unavailable);
    } else if (response.ok && path === interruptedPath) {
      interruptedPath = undefined;
      announce("");
    }
    if (response.ok && path === "/replay/catalogue") {
      const group = document.getElementById("public-replay-catalogue");
      if (group) response.clone().json().then(entries => {
        group.hidden = !Object.values(entries ?? {}).some(item => cataloguePaths.has(item?.path));
      }).catch(() => {});
    }
    return response;
  }

  reload.addEventListener("click", () => window.location.reload());
  window.ptPlusPublicConnection = Object.freeze({
    starting: "Connecting to PT Plus…",
    revisionMismatch: "PT Plus was updated. Reload this page to reconnect.",
    unavailable: code => code === 429 ? busy : unavailable,
    bootstrap: signal => send("/sessions", {method: "POST", body: "", signal}),
    request,
  });
})();
