// The static preview uses an in-memory workout driven by a monotonic clock.
// Workout controls and rendering are shared with the Pi status page.
(() => {
  const repInterval = 2200;
  const defaults = [4, 6];
  let stage, target, saved, start, setStart, stop, completed, current;

  function reset() {
    stage = "initialized";
    target = defaults;
    saved = null;
    start = setStart = stop = null;
    completed = current = 0;
  }
  reset();

  function advance(now) {
    if (stage !== "active") return;
    current = Math.min(target[1], Math.floor((now - setStart) / repInterval));
    if (current === target[1]) {
      completed += 1;
      if (completed === target[0]) {
        stop = setStart + target[1] * repInterval;
        stage = "complete";
      } else {
        stage = "rest";
      }
    }
  }

  globalThis.ptPlusDemo = {
    snapshot() {
      const now = performance.now();
      advance(now);
      return {
        stage, connected: true, sets: target[0], reps: target[1], saved,
        ticket: "", can_begin: stage === "waiting_readiness", vision_ready: true,
        elapsed: start === null ? 0 : Math.floor(((stop ?? now) - start) / 1000),
        sets_done: completed, current_reps: current, audio_available: false,
        checks: [{label: "Simulated input", state: "unknown", reason: "This demo generates counts on a timer."}],
        cue: stage === "rest" ? "Take a breath. Start the next set when you’re ready." : null,
      };
    },
    act(action, sets, reps) {
      const now = performance.now();
      advance(now);
      switch (action) {
        case "/squats":
          if (stage !== "initialized") break;
          stage = "waiting_plan";
          return "";
        case "/save-plan":
          if (!["waiting_plan", "waiting_readiness"].includes(stage)) break;
          if (!Number.isInteger(sets) || sets < 1 || sets > 8 ||
              !Number.isInteger(reps) || reps < 1 || reps > 30) {
            return "Enter 1–8 sets and 1–30 reps per set.";
          }
          target = saved = [sets, reps];
          stage = "waiting_readiness";
          return "";
        case "/begin":
          if (stage !== "waiting_readiness" || sets !== saved[0] || reps !== saved[1]) break;
          start = setStart = now;
          stage = "active";
          return "";
        case "/next-set":
          if (stage !== "rest") break;
          setStart = now;
          current = 0;
          stage = "active";
          return "";
        case "/finish":
          if (stage === "active" || stage === "rest") {
            stop = now;
            stage = "stopped";
            return "";
          }
          if (!["waiting_plan", "waiting_readiness"].includes(stage)) break;
          stage = "refused";
          return "";
        case "/new-workout":
          if (!["complete", "stopped", "refused"].includes(stage)) break;
          reset();
          return "";
      }
      return "That action is unavailable. Check the current workout status.";
    },
  };
})();
