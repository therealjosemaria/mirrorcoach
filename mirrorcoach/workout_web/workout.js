(() => {
  const lookup = id => document.getElementById(id);
  const status = lookup("status");
  const sets = lookup("sets");
  const reps = lookup("reps");
  const begin = lookup("begin");
  const plan = lookup("plan-form");
  const demo = globalThis.ptPlusDemo;
  const setup = new Set(["waiting_plan", "waiting_readiness"]);
  const running = new Set(["active", "rest"]);
  const done = new Map([["complete", "Complete"], ["stopped", "Ended"], ["refused", "Canceled"]]);
  let draft = plan.dataset.draft === "true";
  let latest;
  let online = true;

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
    if (!view.connected) return ["Waiting for glasses", "waiting"];
    if (view.stage === "active") {
      if (demo) return ["Demo in progress", "live"];
      return view.vision_ready ? ["Live", "live"] : ["Waiting for a clear view", "waiting"];
    }
    if (view.stage === "rest") return ["Resting", "waiting"];
    if (done.has(view.stage)) return [done.get(view.stage), "done"];
    return view.can_begin ? ["Ready to begin", "live"] : [demo ? "Demo" : "Setup", "waiting"];
  }

  function applyFormState(view) {
    if (!draft) {
      sets.value = view.sets;
      reps.value = view.reps;
    }
    const differs = view.saved && (Number(sets.value) !== view.saved[0] || Number(reps.value) !== view.saved[1]);
    begin.disabled = !online || !view.can_begin || Boolean(differs);
    const hint = lookup("start-hint");
    hint.hidden = !view.saved || (!differs && view.can_begin);
    text(hint, differs ? "Save your edits before you begin." : "Get your full body in the mirror to begin.");
  }

  function render(view) {
    const [message, tone] = label(view);
    const {stage} = view;
    text(status, message);
    status.dataset.tone = tone;
    text(lookup("elapsed"), elapsed(view.elapsed));
    text(lookup("sets-done"), `${view.sets_done} / ${view.sets}`);
    text(lookup("reps-done"), `${view.current_reps} / ${view.reps}`);
    text(lookup("saved-plan"), view.saved ? `Saved plan · ${view.saved[0]} × ${view.saved[1]}` : "Save a plan to unlock Begin workout.");
    lookup("connect-note").hidden = view.connected;
    lookup("select-form").hidden = !view.connected || stage !== "initialized";
    plan.hidden = !setup.has(stage);
    lookup("workout-actions").hidden = !(setup.has(stage) || running.has(stage) || done.has(stage));
    lookup("next-form").hidden = stage !== "rest";
    lookup("finish-form").hidden = !(setup.has(stage) || running.has(stage));
    lookup("new-form").hidden = !done.has(stage);
    lookup("voice-note").hidden = Boolean(demo) || view.audio_available || !view.connected || stage === "initialized" || done.has(stage);
    text(lookup("finish-form").querySelector("button"), running.has(stage) ? "Finish workout" : "Cancel setup");
    document.querySelectorAll("form button").forEach(button => { button.disabled = false; });
    lookup("next-form").querySelector("button").disabled = !view.vision_ready;
    document.querySelectorAll("input[name=ticket]").forEach(input => { input.value = view.ticket; });
    applyFormState(view);
    const guidance = lookup("guidance");
    text(guidance, view.cue || "");
    guidance.hidden = !view.cue;
    const checks = lookup("checks");
    if (checks.children.length !== view.checks.length) checks.replaceChildren(...view.checks.map(() => {
      const li = document.createElement("li");
      const dot = document.createElement("span");
      dot.className = "check-dot";
      const words = document.createElement("div");
      words.append(document.createElement("strong"), document.createElement("small"));
      li.append(dot, words);
      return li;
    }));
    view.checks.forEach((check, index) => {
      const row = checks.children[index];
      row.firstElementChild.dataset.state = check.state;
      text(row.querySelector("strong"), check.label);
      text(row.querySelector("small"), check.reason);
    });
  }

  [sets, reps].forEach(input => input.addEventListener("input", () => {
    draft = true;
    if (latest) applyFormState(latest);
  }));

  async function poll() {
    const abort = new AbortController();
    const deadline = setTimeout(() => abort.abort(), 2200);
    try {
      const response = await fetch("/api/status", {cache: "no-store", signal: abort.signal});
      if (!response.ok) throw Error("Status unavailable");
      latest = await response.json();
      online = true;
      render(latest);
    } catch {
      online = false;
      text(status, "Connection lost");
      status.dataset.tone = "waiting";
      document.querySelectorAll("form button").forEach(button => { button.disabled = true; });
      lookup("guidance").hidden = true;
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
    poll();
  }
})();
