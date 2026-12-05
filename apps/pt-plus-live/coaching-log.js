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
  // Landmark and framing checks can flip several times a second while a
  // person moves. Log a check only after its new state has persisted.
  const checkSettleMs = 2000;
  const entries = new Map(), active = new Map(), episodes = new Map(), seen = new Set();
  const checkStates = new Map(), pendingChecks = new Map();
  const historyLimit = 500;
  const clock = () => (typeof performance !== "undefined" ? performance.now() : Date.now());
  let serial = 0, workoutId;
  function reset() {
    entries.clear(); active.clear(); episodes.clear(); seen.clear();
    checkStates.clear(); pendingChecks.clear(); list.replaceChildren();
  }
  function timestamp(seconds) {
    if (!Number.isFinite(seconds) || seconds < 0) return "Time unknown";
    const value = Math.floor(seconds), minutes = Math.floor(value / 60), rest = value % 60;
    return `${String(minutes).padStart(2, "0")}:${String(rest).padStart(2, "0")}`;
  }
  // The completed-rep total places an entry in time. It does not say which
  // repetition an observation belongs to.
  function repContext(rep) {
    if (!Number.isSafeInteger(rep) || rep < 0) return "";
    return rep === 0 ? " · Before rep 1" : ` · After rep ${rep}`;
  }
  function completedReps(view) {
    return Number.isSafeInteger(view?.total_reps) ? view.total_reps : view?.current_reps;
  }
  function add(label, elapsed, component, rep, speechStatus = "Not spoken") {
    const id = ++serial, item = document.createElement("li");
    const description = document.createElement("span");
    description.textContent = `${timestamp(elapsed)}${repContext(rep)} · ${label}`;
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
      // Feed changes arrive with camera open/close responses rather than a
      // per-frame stream, so they are logged as soon as they are reported.
      "Fresh video": {key: "video", immediate: true, green: "Camera frames available", red: "Fresh camera frames unavailable", unknown: "Camera frames unverified"},
      "Person in view": {key: "body", green: "Person in view", red: "Person view needs attention", unknown: "Person view unverified"},
      "Full body in frame": {key: "body", green: "Person in view", red: "Person view needs attention", unknown: "Person view unverified"},
      "Centered in frame": {key: "position", green: "Position check passed", red: "Position check needs attention", unknown: "Position unverified"},
      "Squat tracking landmarks": {key: "landmarks", green: "Squat tracking landmarks detected", red: "Squat tracking landmarks need attention", unknown: "Squat tracking landmarks unverified"},
      "Body landmarks": {key: "landmarks", green: "Squat tracking landmarks detected", red: "Squat tracking landmarks need attention", unknown: "Squat tracking landmarks unverified"},
    };
    if (!Array.isArray(view.checks)) return;
    const now = clock();
    for (const check of view.checks) {
      const definition = definitions[check?.label], state = check?.state;
      if (!definition?.key || !["green", "red", "unknown"].includes(state)) continue;
      const key = definition.key, prior = checkStates.get(key);
      if (prior === state) {
        pendingChecks.delete(key);
        continue;
      }
      // An unmeasured initial state is not a detection or an out-of-frame claim.
      if (prior === undefined && state === "unknown") {
        checkStates.set(key, state);
        continue;
      }
      const pending = pendingChecks.get(key);
      if (!definition.immediate && pending?.state !== state) {
        pendingChecks.set(key, {state, since: now, elapsed: view.elapsed, rep: completedReps(view)});
        continue;
      }
      if (!definition.immediate && now - pending.since < checkSettleMs) continue;
      pendingChecks.delete(key);
      checkStates.set(key, state);
      const first = definition.immediate ? {elapsed: view.elapsed, rep: completedReps(view)} : pending;
      add(definition[state], first.elapsed, undefined, first.rep, "Observed");
    }
  }
  function observe(row) {
    const view = row?.workout;
    if (view?.stage !== "active") return;
    selectWorkout(view);
    observeChecks(view);
    const rep = completedReps(view);
    const evidence = row.correction_evidence || {};
    const offered = new Set((row.events || []).filter(e => e?.kind === "correction")
      .map(e => components[e.text]).filter(Boolean));
    for (const component of Object.keys(labels)) {
      if (evidence[component] === "cleared") active.delete(component);
      else if ((evidence[component] === "warranted" || offered.has(component)) && !active.has(component)) {
        // A brief clearance within the same completed-rep interval continues
        // that row. Detection after a later rep starts a new row.
        const episode = episodes.get(component);
        if (episode && episode.rep === rep && entries.has(episode.id)) active.set(component, episode.id);
        else episodes.set(component, {id: add(labels[component], view.elapsed, component, rep), rep});
      }
    }
    // The current live adapter emits no affirmations. If it starts emitting
    // explicit ones later, show the event without treating clearance as praise.
    for (const event of row.events || []) {
      if (event?.kind !== "affirmation" || typeof event.text !== "string" || !event.text.trim()
          || !Number.isSafeInteger(event.id) || seen.has(event.id)) continue;
      seen.add(event.id);
      if (seen.size > 100) seen.delete(seen.values().next().value);
      add(event.text.trim().slice(0, 140), view.elapsed, undefined, rep);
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
