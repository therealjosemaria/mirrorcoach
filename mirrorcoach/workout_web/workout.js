(() => {
  const lookup = id => document.getElementById(id);
  const status = lookup("status");
  const sets = lookup("sets");
  const reps = lookup("reps");
  const begin = lookup("begin");
  const plan = lookup("plan-form");
  const dock = lookup("manual-start");
  const cancelStart = lookup("cancel-manual-start");
  const submitButtons = document.querySelectorAll('button[type="submit"]');
  const demo = globalThis.ptPlusDemo;
  const main = document.querySelector("main");
  const phoneCamera = main.hasAttribute("data-phone-camera");
  const manualCamera = main.hasAttribute("data-manual-camera");
  const setup = new Set(["waiting_plan", "waiting_readiness"]);
  const running = new Set(["active", "rest"]);
  const done = new Map([["complete", "Complete"], ["stopped", "Ended"], ["refused", "Canceled"]]);
  let draft = plan?.dataset.draft === "true";
  let latest;
  let online = true;
  let actionPending = false;
  let actionSequence = 0;

  if (phoneCamera) {
    const desktop = matchMedia("(min-width: 960px)");
    const readiness = lookup("readiness-panel");
    const expandReadiness = () => { readiness.open = desktop.matches; };
    expandReadiness();
    desktop.addEventListener("change", expandReadiness);
  }

  function text(node, content) {
    if (node.textContent !== content) node.textContent = content;
  }

  function elapsed(seconds) {
    const pad = value => String(value).padStart(2, "0");
    const hours = Math.floor(seconds / 3600);
    const clock = `${pad(Math.floor(seconds / 60) % 60)}:${pad(seconds % 60)}`;
    return hours ? `${hours}:${clock}` : clock;
  }

  function label(view) {
    if (manualCamera && done.has(view.stage)) {
      return [view.stage === "refused" ? "Canceled" : "Workout complete", "done"];
    }
    if (!view.connected) return [phoneCamera ? "Camera off" : "Waiting for glasses", "waiting"];
    if (view.stage === "active") {
      if (demo) return ["Demo in progress", "live"];
      if (manualCamera) {
        if (!view.count_ready || !view.motion_ready) return ["Getting ready", "waiting"];
        return [view.current_reps ? "Counting reps" : "Ready to squat", "live"];
      }
      if (view.camera_reacquiring) return ["Waiting to resume", "waiting"];
      return (phoneCamera ? view.motion_ready : view.vision_ready) ? ["Live", "live"] : ["Waiting for a clear view", "waiting"];
    }
    if (view.stage === "rest") return ["Resting", "waiting"];
    if (done.has(view.stage)) return [done.get(view.stage), "done"];
    if (view.manual_start_pending || view.voice_start_pending) return ["Start queued", "waiting"];
    return view.can_begin ? ["Ready to begin", "live"] : [demo ? "Demo" : "Setup", "waiting"];
  }

  function applyFormState(view) {
    if (!draft) [sets.value, reps.value] = [view.sets, view.reps];
    const valid = sets.validity.valid && reps.validity.valid;
    const pendingStart = view.manual_start_pending || view.voice_start_pending;
    const canContinue = phoneCamera ? view.connected && !pendingStart : view.can_begin;
    begin.disabled = !online || actionPending || !canContinue || !valid;
    const hint = lookup("start-hint");
    hint.hidden = phoneCamera || view.can_begin;
    if (!dock) return;
    dock.hidden = !setup.has(view.stage);
    text(begin, pendingStart ? "Start requested" : "Continue without voice");
    cancelStart.hidden = !pendingStart;
    sets.readOnly = reps.readOnly = Boolean(pendingStart);
    plan.querySelector('button[type="submit"]').disabled = !online || actionPending || Boolean(pendingStart);
    const failedFraming = view.checks.slice(0, 6).find(row => row.state === "red")
      ?? view.checks.slice(0, 6).find(row => row.state === "unknown");
    const framing = failedFraming?.reason || "Keep your head and shoes in view.";
    let message = "Start the workout without answering the coach.";
    if (!view.connected) message = "Enable the camera to continue.";
    else if (view.voice_start_pending) message = "Plan saved. Starting when you're in view. " + framing;
    else if (view.manual_start_pending) message = "Waiting to start. " + framing;
    else if (view.readiness_waits_for_view && view.audio_available)
      message = "Waiting for a clear view before the readiness question. " + framing;
    else if (view.stage === "waiting_readiness" &&
             /^(Start paused|I didn't catch)/.test(view.message || "")) message = view.message;
    else if (view.message?.includes("expired")) message = view.message;
    else if (!view.vision_ready) message = "You can confirm now. Counting waits for a clear view.";
    text(lookup("manual-start-status"), message);
  }

  function render(view) {
    const [message, tone] = label(view);
    const {stage} = view;
    text(status, message);
    status.dataset.tone = tone;
    lookup("workout-progress").hidden = !(running.has(stage) || stage === "complete" || stage === "stopped");
    text(lookup("elapsed"), elapsed(view.elapsed));
    submitButtons.forEach(button => { button.disabled = !online || actionPending; });
    if (manualCamera) {
      text(lookup("reps-done"), String(view.current_reps));
      lookup("finish-form").hidden = !running.has(stage);
    } else {
      text(lookup("sets-done"), `${view.sets_done} / ${view.sets}`);
      const completedFinalSet = phoneCamera && stage === "complete";
      text(lookup("reps-done-label"), completedFinalSet ? "Reps in final set" : "Reps this set");
      text(lookup("reps-done"), `${completedFinalSet ? view.reps : view.current_reps} / ${view.reps}`);
      const hint = phoneCamera ? "Set your targets, then tap Continue without voice." : "Set your targets, then tap Begin workout.";
      text(lookup("saved-plan"), view.saved ? `Saved plan · ${view.saved[0]} × ${view.saved[1]}` : hint);
      lookup("select-form").hidden = !view.connected || stage !== "initialized";
      plan.hidden = !setup.has(stage);
      const nextForm = lookup("next-form");
      nextForm.hidden = stage !== "rest";
      nextForm.querySelector("button").disabled = !online || actionPending || !view.vision_ready;
      const dockHasCancel = phoneCamera && (view.manual_start_pending || view.voice_start_pending);
      lookup("finish-form").hidden = dockHasCancel || !(setup.has(stage) || running.has(stage));
    }
    if (phoneCamera && !manualCamera) text(lookup("counting-status"), view.counting_status || "");
    lookup("connect-note").hidden = phoneCamera || view.connected;
    lookup("workout-actions").hidden = !(setup.has(stage) || running.has(stage) || done.has(stage));
    lookup("new-form").hidden = !done.has(stage);
    if (!manualCamera) {
      lookup("voice-note").hidden = Boolean(demo) || view.audio_available || !view.connected || stage === "initialized" || done.has(stage);
    }
    text(lookup("finish-form").querySelector("button"), running.has(stage) ? "Finish workout" : "Cancel setup");
    document.querySelectorAll("input[name=ticket]").forEach(input => { input.value = view.ticket; });
    if (!manualCamera) applyFormState(view);
    if (manualCamera && main.dataset.stage !== stage) {
      main.dataset.stage = stage;
      window.dispatchEvent(new Event("pt-squat-stage"));
    }
    const guidance = lookup("guidance");
    text(guidance, view.cue || "");
    guidance.hidden = !view.cue;
    const checks = lookup("checks");
    const displayedChecks = manualCamera ? view.checks.slice(0, 6) : view.checks;
    if (checks.children.length !== displayedChecks.length) checks.replaceChildren(...displayedChecks.map(() => {
      const li = document.createElement("li");
      const dot = document.createElement("span");
      dot.className = "check-dot";
      const words = document.createElement("div");
      words.append(document.createElement("strong"), document.createElement("small"));
      li.append(dot, words);
      return li;
    }));
    displayedChecks.forEach((check, index) => {
      const row = checks.children[index];
      row.firstElementChild.dataset.state = check.state;
      text(row.querySelector("strong"), check.label);
      text(row.querySelector("small"), check.reason);
    });
  }

  if (!manualCamera) {
    for (const input of [sets, reps]) {
      input.addEventListener("input", () => {
        draft = true;
        if (latest) applyFormState(latest);
      });
    }
  }

  async function poll() {
    const startedDuringAction = actionSequence;
    const abort = new AbortController();
    const deadline = setTimeout(() => abort.abort(), 2200);
    try {
      const response = await fetch("/api/status", {cache: "no-store", signal: abort.signal});
      if (!response.ok) throw Error("Status unavailable");
      const view = await response.json();
      if (actionPending || startedDuringAction !== actionSequence) return;
      latest = view;
      online = true;
      render(latest);
    } catch {
      if (actionPending || startedDuringAction !== actionSequence) return;
      online = false;
      text(status, "Connection lost");
      status.dataset.tone = "waiting";
      submitButtons.forEach(button => { button.disabled = true; });
      lookup("guidance").hidden = true;
      if (dock && !dock.hidden) text(lookup("manual-start-status"), "Connection lost. Reconnect before starting.");
    } finally {
      clearTimeout(deadline);
      setTimeout(poll, 850);
    }
  }

  if (demo) {
    const showDemo = () => {
      latest = demo.snapshot();
      render(latest);
    };
    document.querySelectorAll("form").forEach(form => form.addEventListener("submit", event => {
      event.preventDefault();
      const action = event.submitter?.getAttribute("formaction") ?? form.getAttribute("action");
      const message = demo.act(action, Number(sets.value), Number(reps.value));
      const feedback = lookup("feedback");
      text(feedback, message);
      feedback.hidden = !message;
      if (!message) draft = false;
      showDemo();
    }));
    showDemo();
    setInterval(showDemo, 200);
  } else {
    if (phoneCamera) {
      window.addEventListener("pt-workout-view", event => {
        if (manualCamera && (actionPending || event.detail.revision < latest?.revision)) return;
        actionSequence += 1;
        latest = event.detail;
        online = true;
        render(latest);
      });
      document.querySelectorAll("form").forEach(form => form.addEventListener("submit", async event => {
        event.preventDefault();
        if (actionPending || event.submitter?.disabled) return;
        actionPending = true;
        actionSequence += 1;
        submitButtons.forEach(button => { button.disabled = true; });
        const signal = AbortSignal.timeout(5000);
        const action = event.submitter?.getAttribute("formaction") ?? form.getAttribute("action");
        const body = new URLSearchParams(new FormData(form)).toString();
        const camera = manualCamera && action === "/finish" ? lookup("camera-on") : null;
        if (camera) {
          window.dispatchEvent(new Event("pt-camera-stop-request"));
          camera.disabled = true;
        }
        const feedback = lookup("feedback");
        try {
          const response = await fetch(action, {
            method: "POST", signal, headers: {"Content-Type": "application/x-www-form-urlencoded"},
            body,
          });
          const result = await response.json();
          text(feedback, result.message || "");
          feedback.hidden = !result.message;
          if (result.message && action === "/begin" && dock) {
            dock.insertBefore(feedback, dock.firstChild);
          }
          if (response.ok) draft = false;
          if (result.view) {
            latest = result.view;
            render(latest);
          }
        } catch {
          text(feedback, "The Pi did not confirm that action. Check the workout status.");
          feedback.hidden = false;
        } finally {
          actionPending = false;
          if (camera) camera.disabled = false;
          if (latest) render(latest);
        }
      }));
    }
    poll();
  }
})();
