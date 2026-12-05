(() => {
  "use strict";

  const slotSeconds = 1.25;
  const clipCount = 100;
  const waitForClipMs = 800;
  const maxPendingAgeMs = 1400;
  const correctionQueueAgeMs = 15000;
  const correctionGapReps = 3;
  const historyKey = "pt-plus-correction-history-v1";
  const workoutIdPattern = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
  const unavailable = "Spoken counts are unavailable. Tap Enable count audio. The on-screen count can continue.";
  const mediaUnavailable = "Spoken counts could not play. Tap Test count audio. The on-screen count can continue.";
  const AudioContext = window.AudioContext || window.webkitAudioContext;
  const OfflineAudioContext = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  const device = window.navigator;
  const agent = device?.userAgent ?? "";
  const appleMobile = /iPhone|iPad|iPod/.test(agent) || (/Macintosh/.test(agent) && device.maxTouchPoints > 1);
  const media = appleMobile && OfflineAudioContext && window.Audio ? new window.Audio() : null;
  const sampleRate = 24000;
  const correctionURLs = {
    "Place your feet about shoulder-width apart.": "/coach-correction-stance.mp3",
    "As you lower, move your hips back.": "/coach-correction-hip.mp3",
    "As you squat, lift your chest and keep it facing forward.": "/coach-correction-torso.mp3",
  };
  const correctionComponents = {
    "Place your feet about shoulder-width apart.": "stance",
    "As you lower, move your hips back.": "hips",
    "As you squat, lift your chest and keep it facing forward.": "torso",
  };
  const transitionURL = "/coach-transition-also.mp3";
  const correctionClips = Object.create(null);
  const status = document.getElementById("live-audio-status");
  const caption = document.getElementById("live-coach-caption");
  const retry = document.getElementById("live-audio-retry");
  const checks = document.getElementById("live-audio-checks");
  const speech = window.speechSynthesis;
  let audio, buffer, bytes, decoding, playing, pending, wakeup, prepared, lastCount = 0;
  let totalReps = 0, workoutId = null, activeCorrection, seriesCount = 0, nextCorrectionAt = 0, seriesKeepUntil = 0, currentEvidence = {};
  const pendingCorrections = new Map(), lastPlayedRep = new Map(), lastKnownEvidence = new Map();
  const resolvedAtRep = new Map(), warrantedAtRep = new Map();

  function clearStoredHistory() {
    try { window.sessionStorage?.removeItem(historyKey); } catch {}
  }

  function persistHistory() {
    if (!workoutId) return;
    const components = {};
    for (const component of ["stance", "hips", "torso"]) {
      if (lastPlayedRep.has(component)) components[component] = lastPlayedRep.get(component);
    }
    const resolved = {};
    for (const [component, rep] of resolvedAtRep) resolved[component] = rep;
    const record = {workoutId, components};
    if (Object.keys(resolved).length) record.resolved = resolved;
    try { window.sessionStorage?.setItem(historyKey, JSON.stringify(record)); } catch {}
  }

  function resumeHistory(id, total) {
    if (typeof id !== "string" || !workoutIdPattern.test(id)) {
      if (workoutId !== null) { lastPlayedRep.clear(); lastKnownEvidence.clear(); resolvedAtRep.clear(); warrantedAtRep.clear(); totalReps = 0; }
      workoutId = null;
      clearStoredHistory();
      return;
    }
    if (id === workoutId) return;
    workoutId = id;
    lastPlayedRep.clear();
    lastKnownEvidence.clear();
    resolvedAtRep.clear();
    warrantedAtRep.clear();
    totalReps = 0;
    try {
      const record = JSON.parse(window.sessionStorage?.getItem(historyKey) || "null");
      if (!record || record.workoutId !== id || !record.components || typeof record.components !== "object"
          || Array.isArray(record.components) || Object.keys(record).some(key => !["workoutId", "components", "resolved"].includes(key))
          || Object.entries(record.components).some(([key, value]) => !["stance", "hips", "torso"].includes(key)
              || !Number.isSafeInteger(value) || value < 0 || value > total)
          || (record.resolved !== undefined && (!record.resolved || typeof record.resolved !== "object"
              || Array.isArray(record.resolved) || Object.entries(record.resolved).some(([key, value]) =>
                !Object.hasOwn(record.components, key) || !Number.isSafeInteger(value)
                || value < record.components[key] || value > total)))) {
        clearStoredHistory();
        return;
      }
      for (const [component, value] of Object.entries(record.components)) lastPlayedRep.set(component, value);
      for (const [component, value] of Object.entries(record.resolved ?? {})) {
        resolvedAtRep.set(component, value);
        lastKnownEvidence.set(component, "cleared");
      }
    } catch { clearStoredHistory(); }
  }
  let captionTimer;
  let activated = false, cameraRunning = false;

  function showAudioChecks(show) {
    if (retry) retry.hidden = !show;
    if (checks) checks.hidden = !show;
  }

  function feedback(message) {
    if (status) {
      status.textContent = message;
      status.hidden = !message;
    }
    showAudioChecks(message || (media && cameraRunning));
  }

  function clearCaption() {
    clearTimeout(captionTimer);
    if (caption) {
      caption.hidden = true;
      caption.textContent = "";
    }
  }

  function showUnspokenCorrection(text) {
    if (!cameraRunning || !caption) return;
    clearCaption();
    caption.textContent = text;
    caption.hidden = false;
    feedback("Coach voice unavailable. Read the suggestion on screen.");
    captionTimer = setTimeout(clearCaption, 5000);
  }

  function fetchClips() {
    const download = window.fetch("/squat-counts.mp3", {signal: AbortSignal.timeout(10000)})
      .then(response => {
        if (!response.ok) throw Error("Count audio unavailable");
        return response.arrayBuffer();
      }).catch(() => {
        if (bytes === download) bytes = undefined;
        return null;
      });
    bytes = download;
  }

  // Fixed coaching phrases are generated in Michael's voice ahead of time.
  // Failure to prepare a clip produces a readable caption, never a different voice.
  function fetchCorrections() {
    for (const [text, url] of [...Object.entries(correctionURLs), ["__also__", transitionURL]]) {
      const clip = correctionClips[text] = {};
      window.fetch(url, {signal: AbortSignal.timeout(10000)})
        .then(response => response.ok ? response.arrayBuffer() : Promise.reject(Error("Coach audio unavailable")))
        .then(raw => {
          clip.raw = raw;
          if (media) clip.blob = new Blob([raw], {type: "audio/mpeg"});
          else decodeCorrection(clip);
        }).catch(() => {});
    }
  }

  function decodeCorrection(clip) {
    if (!audio || !clip.raw || clip.buffer || clip.decoding) return;
    clip.decoding = true;
    audio.decodeAudioData(clip.raw.slice(0)).then(decoded => {
      if (decoded && decoded.duration > 0) clip.buffer = decoded;
    }).catch(() => {}).finally(() => { clip.decoding = false; });
  }

  function loadClips() {
    if (buffer || decoding) return;
    const decoder = media ? new OfflineAudioContext(1, 1, sampleRate) : audio;
    if (!bytes) fetchClips();
    decoding = bytes.then(raw => raw && decoder.decodeAudioData(raw))
      .then(decoded => {
        if (!decoded || decoded.duration < clipCount * slotSeconds - .01) return;
        buffer = decoded;
        if (media) prepareClip(pending?.number ?? lastCount + 1);
      }).catch(() => {})
      .finally(() => {
        bytes = decoding = undefined;
        drain();
      });
  }

  function finished(cue) {
    if (playing !== cue) return;
    clearTimeout(cue.deadline);
    playing = undefined;
    if (cue.correction) clearCaption();
    if (cue.component && cue.started) {
      try { window.ptCoachingLog?.playback(cue.logId, "spoken"); } catch {}
    }
    cue.release?.();
    if (cue.continueWith) {
      cue.continueWith();
      return;
    }
    if (cue.correction) {
      activeCorrection = undefined;
      if (seriesCount >= 2) {
        nextCorrectionAt = performance.now() + 5000;
        seriesKeepUntil = performance.now() + correctionQueueAgeMs;
      } else if (seriesCount === 1) {
        // A follow-up arriving shortly after the first cue remains part of
        // the same conversational sequence even if the queue was momentarily empty.
        nextCorrectionAt = 0;
        seriesKeepUntil = performance.now() + 5000;
      }
    }
    drain();
  }

  function wave(length, sample) {
    const view = new DataView(new ArrayBuffer(44 + length * 2));
    view.setUint32(0, 0x52494646); // RIFF
    view.setUint32(4, view.byteLength - 8, true);
    view.setUint32(8, 0x57415645); // WAVE
    view.setUint32(12, 0x666d7420); // fmt
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true); // PCM
    view.setUint16(22, 1, true); // Mono
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    view.setUint32(36, 0x64617461); // data
    view.setUint32(40, length * 2, true);
    for (let i = 0; i < length; i++) {
      const value = Math.max(-1, Math.min(1, sample(i)));
      view.setInt16(44 + i * 2, Math.round(value * (value < 0 ? 32768 : 32767)), true);
    }
    return new Blob([view.buffer], {type: "audio/wav"});
  }

  function prepareClip(number) {
    if (prepared?.number === number || number > clipCount) return;
    const length = sampleRate * slotSeconds;
    const start = (number - 1) * length;
    const channel = buffer.getChannelData(0);
    prepared = {number, blob: wave(length, i => channel[start + i] ?? 0)};
  }

  function playMedia(blob, message = "", correctionText = "", onStarted, continueWith) {
    const url = URL.createObjectURL(blob);
    const cue = {
      stop: () => media.pause(),
      correction: !!correctionText,
      component: correctionText && !continueWith ? activeCorrection?.component : undefined,
      logId: correctionText && !continueWith ? activeCorrection?.logId : undefined,
      started: false,
      continueWith,
      release() {
        media.onended = media.onerror = null;
        URL.revokeObjectURL(url);
      },
    };
    playing = cue;
    const fail = () => {
      if (playing !== cue) return;
      if (!correctionText) feedback(mediaUnavailable);
      if (correctionText && !continueWith) activeCorrection = undefined;
      stopCue(cue, !continueWith);
      if (continueWith) { continueWith(); return; }
      if (correctionText && !playing && cameraRunning) showUnspokenCorrection(correctionText);
    };
    media.onended = () => { if (media.ended) finished(cue); };
    media.onerror = fail;
    cue.deadline = setTimeout(fail, correctionText ? 8000 : 1900);
    try {
      media.src = url;
      media.play().then(() => {
        if (playing === cue) {
          cue.started = true;
          feedback(message);
          onStarted?.();
          if (correctionText && caption) {
            caption.textContent = correctionText;
            caption.hidden = false;
          }
        }
      }, fail);
    } catch {
      fail();
    }
    return true;
  }

  function playClip(number) {
    if (media) {
      prepareClip(number);
      const playingClip = playMedia(prepared.blob);
      prepareClip(number + 1);
      return playingClip;
    }
    const source = audio.createBufferSource();
    source.buffer = buffer;
    source.connect(audio.destination);
    const cue = {stop: () => source.stop(), webAudio: true};
    source.onended = () => finished(cue);
    try {
      source.start(0, (number - 1) * slotSeconds, slotSeconds);
    } catch {
      source.disconnect();
      return false;
    }
    playing = cue;
    // A Safari interruption can suspend the context before onended runs.
    cue.deadline = setTimeout(() => stopCue(cue), (slotSeconds + .3) * 1000);
    feedback("");
    return true;
  }

  function playLocalSpeech(number) {
    if (!speech || !window.SpeechSynthesisUtterance) return false;
    const voice = speech.getVoices().find(candidate => candidate.localService && /^en(?:-|$)/i.test(candidate.lang));
    if (!voice) return false;
    const utterance = new window.SpeechSynthesisUtterance(String(number));
    utterance.voice = voice;
    const cue = {stop: () => speech.cancel()};
    const fail = () => {
      if (playing !== cue) return;
      feedback(unavailable);
      finished(cue);
    };
    utterance.onstart = () => {
      if (playing === cue) feedback("");
    };
    utterance.onend = () => finished(cue);
    utterance.onerror = fail;
    cue.deadline = setTimeout(() => {
      if (playing !== cue) return;
      feedback(unavailable);
      stopCue(cue);
    }, 3000);
    playing = cue;
    try {
      speech.speak(utterance);
    } catch {
      fail();
      return false;
    }
    return true;
  }

  function playCorrectionClip(text, onStarted, continueWith) {
    const clip = correctionClips[text];
    if (!clip) return false;
    const captionText = text === "__also__" ? "Also…" : text;
    if (media) return clip.blob ? playMedia(clip.blob, "", captionText, onStarted, continueWith) : false;
    if (!clip.buffer || audio?.state !== "running") return false;
    const source = audio.createBufferSource();
    source.buffer = clip.buffer;
    source.connect(audio.destination);
    const cue = {correction: true, component: !continueWith ? activeCorrection?.component : undefined,
      logId: !continueWith ? activeCorrection?.logId : undefined, webAudio: true, started: false, stop: () => source.stop(), continueWith};
    source.onended = () => finished(cue);
    playing = cue;
    try { source.start(0); } catch { playing = undefined; return false; }
    cue.started = true;
    onStarted?.();
    if (caption) { caption.textContent = captionText; caption.hidden = false; }
    cue.deadline = setTimeout(() => stopCue(cue), (clip.buffer.duration + .5) * 1000);
    return true;
  }

  function eligibleCorrection(item) {
    if (item.rep !== totalReps) return false;
    const last = lastPlayedRep.get(item.component);
    if (last === undefined) return true;
    const resolved = resolvedAtRep.get(item.component);
    if (resolved !== undefined) {
      // A clearance can start a new episode only after another completed rep
      // and fresh evidence in that later rep. A flickering landmark in the
      // same standing interval cannot create repeated speech.
      return totalReps > resolved && warrantedAtRep.get(item.component) === totalReps;
    }
    return totalReps - last >= correctionGapReps;
  }

  function playCorrection(item) {
    activeCorrection = item;
    const startMain = () => {
      if (!activated || !cameraRunning || activeCorrection !== item || item.cancelled || !eligibleCorrection(item)) {
        activeCorrection = undefined;
        drain();
        return;
      }
      const started = playCorrectionClip(item.text, () => {
        if (activeCorrection !== item || item.cancelled || !cameraRunning) return;
        try { window.ptCoachingLog?.playback(item.logId, "playing"); } catch {}
        lastPlayedRep.set(item.component, totalReps);
        lastKnownEvidence.set(item.component, "warranted");
        resolvedAtRep.delete(item.component);
        warrantedAtRep.delete(item.component);
        persistHistory();
        seriesCount++;
      });
      if (!started) {
        activeCorrection = undefined;
        showUnspokenCorrection(item.text);
        drain();
      }
    };
    if (seriesCount > 0 && playCorrectionClip("__also__", undefined, startMain)) return true;
    startMain();
    return !!playing;
  }

  function drain() {
    clearTimeout(wakeup);
    if (!activated || playing) return;
    const now = performance.now();
    // Expiry is checked here, not only when a cue is enqueued: a candidate
    // can arrive while a count is still playing and drain only afterwards.
    if (seriesCount > 0 && now > seriesKeepUntil) {
      seriesCount = 0; nextCorrectionAt = 0; seriesKeepUntil = 0;
    }
    for (const [key, item] of pendingCorrections) {
      if (now - item.at > correctionQueueAgeMs || !eligibleCorrection(item)) pendingCorrections.delete(key);
    }
    if (pendingCorrections.size && now >= nextCorrectionAt) {
      const item = pendingCorrections.values().next().value;
      pendingCorrections.delete(item.component);
      try { playCorrection(item); } catch { activeCorrection = undefined; showUnspokenCorrection(item.text); drain(); }
      return;
    }
    if (pendingCorrections.size) {
      wakeup = setTimeout(() => {
        if (playing && !playing.correction) stopCue(playing);
        drain();
      }, Math.max(0, nextCorrectionAt - now));
    }
    if (!pending) return;
    const {number, at} = pending;
    const age = performance.now() - at;
    if (age > maxPendingAgeMs) {
      pending = undefined;
      return;
    }
    const useClip = number <= clipCount && buffer && (media || audio?.state === "running");
    if (number <= clipCount && !useClip && age < waitForClipMs && (media || audio)) {
      wakeup = setTimeout(drain, waitForClipMs - age);
      return;
    }
    pending = undefined;
    try {
      if (useClip && playClip(number)) return;
    } catch {}
    try {
      if (playLocalSpeech(number)) return;
    } catch {}
    feedback(media ? mediaUnavailable : unavailable);
  }

  function audioStateChanged() {
    if (audio.state === "running") {
      if (buffer) feedback("");
      drain();
    } else if (cameraRunning) {
      feedback(unavailable);
      if (playing?.webAudio) stopCue(playing);
    }
  }

  function resumeAudio() {
    if (!audio || audio.state === "closed") return;
    try {
      Promise.resolve(audio.resume()).then(audioStateChanged, audioStateChanged);
    } catch {
      audioStateChanged();
    }
  }

  function start() {
    activated = true;
    if (media) {
      // Safari grants playback to the element started in the tap. Reuse it for every rep.
      if (!playing) playMedia(wave(sampleRate / 20, () => 0));
      try { loadClips(); } catch {}
      return;
    }
    if (!AudioContext) return;
    try {
      if (!audio || audio.state === "closed") {
        audio = new AudioContext();
        audio.addEventListener("statechange", audioStateChanged);
      }
      resumeAudio();
      loadClips();
      Object.values(correctionClips).forEach(decodeCorrection);
    } catch {
      // A supported, local system voice may still speak when Web Audio is unavailable.
    }
    drain();
  }

  function recoverAudio() {
    if (cameraRunning && audio && audio.state !== "running") {
      audioStateChanged();
      resumeAudio();
    }
  }

  function cameraReady() {
    cameraRunning = true;
    if (media) showAudioChecks(true);
    recoverAudio();
  }

  function count(number) {
    if (!Number.isSafeInteger(number) || number <= lastCount) return;
    lastCount = number;
    observeReps(number);
    if (!activated) return;
    if (!playing?.correction) clearCaption();
    pending = {number, at: performance.now()};
    drain();
  }

  function correction(text) {
    if (!activated || !cameraRunning || typeof text !== "string") return;
    const clean = text.trim();
    if (!clean || clean.length > 140) return;
    const component = correctionComponents[clean];
    if (!component) { showUnspokenCorrection(clean); return; }
    if (currentEvidence[component] === "cleared"
        || (lastKnownEvidence.get(component) === "cleared" && currentEvidence[component] !== "warranted")) return;
    let logId;
    try { logId = window.ptCoachingLog?.latest(component); } catch {}
    const item = {text: clean, component, logId, at: performance.now(), rep: totalReps};
    if (!eligibleCorrection(item) || activeCorrection?.component === component) return;
    const existing = pendingCorrections.get(component);
    if (existing) { existing.at = item.at; existing.rep = item.rep; }
    else if (pendingCorrections.size < 3) pendingCorrections.set(component, item);
    // Correction speech takes precedence. Keep the visible count independent,
    // and discard an interrupted spoken count rather than replaying it late.
    if (playing && !playing.correction && performance.now() >= nextCorrectionAt) stopCue(playing);
    drain();
  }

  function observeReps(total) {
    if (!Number.isSafeInteger(total) || total < 0) return;
    totalReps = Math.max(totalReps, total);
    if (activeCorrection && activeCorrection.rep !== totalReps && playing?.correction
        && (!playing.started || playing.continueWith)) {
      activeCorrection.cancelled = true;
      stopCue(playing);
    }
  }

  function observeCorrectionEvidence(evidence, evidenceRep = {}) {
    if (!evidence || typeof evidence !== "object") return;
    currentEvidence = evidence;
    let stopPending = false;
    for (const component of ["stance", "hips", "torso"]) {
      if (evidence[component] === "cleared") {
        const supplied = evidenceRep?.[component];
        const atRep = Number.isSafeInteger(supplied) && supplied >= 0 && supplied <= totalReps
          ? supplied : totalReps;
        if (lastPlayedRep.has(component) && atRep < lastPlayedRep.get(component)) continue;
        // Keep the previous spoken rep even when an issue clears. Otherwise
        // a clear/warranted flicker replays the same cue in the same rep.
        if (lastKnownEvidence.get(component) !== "cleared" && lastPlayedRep.has(component)
            && atRep >= lastPlayedRep.get(component)) {
          resolvedAtRep.set(component, atRep);
          warrantedAtRep.delete(component);
          persistHistory();
        }
        lastKnownEvidence.set(component, "cleared");
        pendingCorrections.delete(component);
        if (activeCorrection?.component === component && playing?.correction
            && (playing.continueWith || !playing.started)) {
          activeCorrection.cancelled = true;
          stopPending = true;
        }
      } else if (evidence[component] === "warranted") {
        lastKnownEvidence.set(component, "warranted");
        warrantedAtRep.set(component, totalReps);
      }
    }
    if (stopPending && playing) stopCue(playing);
  }

  function stopCue(cue, shouldDrain = true) {
    if (playing !== cue) return;
    playing = undefined;
    clearTimeout(cue.deadline);
    if (cue.correction) clearCaption();
    if (cue.component && cue.started) {
      try { window.ptCoachingLog?.playback(cue.logId, "interrupted"); } catch {}
    }
    if (cue.correction && shouldDrain) activeCorrection = undefined;
    try { cue.stop(); } catch {}
    cue.release?.();
    if (shouldDrain) drain();
  }

  function pause() {
    cameraRunning = false;
    pending = undefined;
    pendingCorrections.clear();
    activeCorrection = undefined;
    currentEvidence = {};
    seriesCount = 0;
    nextCorrectionAt = 0;
    seriesKeepUntil = 0;
    clearTimeout(wakeup);
    clearCaption();
    if (playing) stopCue(playing);
    feedback("");
    if (checks) checks.open = false;
  }

  function reset(baseline = 0, newWorkout = true, total = baseline, id = null) {
    pause();
    lastCount = Number.isSafeInteger(baseline) && baseline >= 0 ? baseline : 0;
    const safeTotal = Number.isSafeInteger(total) && total >= 0 ? total : 0;
    if (newWorkout) {
      lastPlayedRep.clear(); lastKnownEvidence.clear(); resolvedAtRep.clear(); warrantedAtRep.clear(); totalReps = 0; clearStoredHistory();
      workoutId = typeof id === "string" && workoutIdPattern.test(id) ? id : null;
    } else {
      resumeHistory(id, safeTotal);
    }
    observeReps(total);
  }

  if (AudioContext || media) { fetchClips(); fetchCorrections(); }
  if (retry && media) retry.textContent = "Test count audio";
  retry?.addEventListener("click", () => {
    if (!media) return start();
    if (playing) return;
    const length = sampleRate * .18;
    const tone = wave(length, i => .32 * Math.sin(Math.PI * i / length) * Math.sin(2 * Math.PI * 523 * i / sampleRate));
    playMedia(tone, "Sound test started. If it was silent, check your iPhone media volume and playback output.");
    try { loadClips(); } catch {}
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") recoverAudio();
  });
  window.addEventListener?.("pt-session-expired", () => {
    pause();
    lastPlayedRep.clear(); lastKnownEvidence.clear(); resolvedAtRep.clear(); warrantedAtRep.clear(); totalReps = 0; workoutId = null; clearStoredHistory();
  });
  window.ptLiveCount = Object.freeze({start, cameraReady, count, correction, observeReps,
    observeCorrectionEvidence, pause, reset});
})();
