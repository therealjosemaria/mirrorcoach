(() => {
  "use strict";
  const list = document.getElementById("coaching-log");
  if (!list) return;
  const labels = {
    stance: "Stance narrower than reference",
    hips: "Hip movement differs from reference",
    torso: "Torso inclination differs from reference",
  };
  const components = {
    "Place your feet about shoulder-width apart.": "stance",
    "As you lower, move your hips back.": "hips",
    "As you squat, lift your chest and keep it facing forward.": "torso",
  };
  const entries = new Map(), active = new Map(), seen = new Set(), checkStates = new Map();
  const historyLimit = 500;
  let serial = 0, workoutId;
  function reset() {
    entries.clear(); active.clear(); seen.clear(); checkStates.clear(); list.replaceChildren();
  }
  function timestamp(seconds) {
    if (!Number.isFinite(seconds) || seconds < 0) return "Time unknown";
    const value = Math.floor(seconds), minutes = Math.floor(value / 60), rest = value % 60;
    return `${String(minutes).padStart(2, "0")}:${String(rest).padStart(2, "0")}`;
  }
  function add(label, elapsed, component, rep, speechStatus = "Not spoken") {
    const id = ++serial, item = document.createElement("li");
    const description = document.createElement("span");
    // Completed rep totals do not identify which rep a detection belongs to.
    const repText = Number.isSafeInteger(rep) && rep > 0 ? `Rep ${rep}` : "Rep unknown";
    description.textContent = `${timestamp(elapsed)} · ${repText} · ${label}`;
    const status = document.createElement("strong");
    status.textContent = speechStatus;
    item.append(description, status); list.prepend(item);
    entries.set(id, {item, status});
    if (component) active.set(component, id);
    while (entries.size > historyLimit) {
      const oldest = entries.keys().next().value, removed = entries.get(oldest);
      entries.delete(oldest); removed.item.remove();
      for (const [key, value] of active) if (value === oldest) active.delete(key);
    }
    return id;
  }
  function selectWorkout(view) {
    if (typeof view?.workout_id === "string" && view.workout_id !== workoutId) {
      reset(); workoutId = view.workout_id;
    }
  }
  function observeChecks(view) {
    const definitions = {
      "Fresh video": {key: "video", green: "Camera frames available", red: "Fresh camera frames unavailable", unknown: "Camera frames unverified"},
      "Person in view": {key: "body", green: "Person in view", red: "Person view needs attention", unknown: "Person view unverified"},
      "Full body in frame": {key: "body", green: "Person in view", red: "Person view needs attention", unknown: "Person view unverified"},
      "Centered in frame": {key: "position", green: "Position check passed", red: "Position check needs attention", unknown: "Position unverified"},
      "Squat tracking landmarks": {key: "landmarks", green: "Squat tracking landmarks detected", red: "Squat tracking landmarks need attention", unknown: "Squat tracking landmarks unverified"},
      "Body landmarks": {key: "landmarks", green: "Squat tracking landmarks detected", red: "Squat tracking landmarks need attention", unknown: "Squat tracking landmarks unverified"},
    };
    if (!Array.isArray(view.checks)) return;
    for (const check of view.checks) {
      const definition = definitions[check?.label], state = check?.state;
      if (!definition?.key || !["green", "red", "unknown"].includes(state)) continue;
      const prior = checkStates.get(definition.key);
      if (prior === state) continue;
      checkStates.set(definition.key, state);
      // An unmeasured initial state is not a detection or an out-of-frame claim.
      if (prior === undefined && state === "unknown") continue;
      const label = definition[state];
      add(label, view.elapsed, undefined, undefined, "Observed");
    }
  }
  function observe(row) {
    const view = row?.workout;
    if (view?.stage !== "active") return;
    selectWorkout(view);
    observeChecks(view);
    const evidence = row.correction_evidence || {};
    const offered = new Set((row.events || []).filter(e => e?.kind === "correction")
      .map(e => components[e.text]).filter(Boolean));
    for (const component of Object.keys(labels)) {
      if (evidence[component] === "cleared") active.delete(component);
      else if ((evidence[component] === "warranted" || offered.has(component)) && !active.has(component)) {
        add(labels[component], view.elapsed, component, row.coaching_rep);
      }
    }
    // The current live adapter emits no affirmations. If it starts emitting
    // explicit ones later, show the event without treating clearance as praise.
    for (const event of row.events || []) {
      if (event?.kind !== "affirmation" || typeof event.text !== "string" || !event.text.trim()
          || !Number.isSafeInteger(event.id) || seen.has(event.id)) continue;
      seen.add(event.id);
      if (seen.size > 100) seen.delete(seen.values().next().value);
      add(event.text.trim().slice(0, 140), view.elapsed, undefined, event.rep);
    }
  }
  function latest(component) { return active.get(component); }
  function playback(id, state) {
    const entry = entries.get(id);
    const text = {playing: "Playing", spoken: "Spoken", interrupted: "Playback interrupted"}[state];
    if (entry && text) entry.status.textContent = text;
  }
  window.addEventListener?.("pt-workout-view", event => {
    const view = event.detail;
    selectWorkout(view);
    // Status updates can report a lost feed before another camera row arrives.
    // Use only explicit active-workout checks; unknown is never a location.
    if (view?.stage === "active") observeChecks(view);
  });
  window.addEventListener?.("pt-session-expired", () => { reset(); workoutId = undefined; });
  window.ptCoachingLog = Object.freeze({observe, latest, playback});
})();
