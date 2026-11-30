(() => {
  "use strict";

  const slotSeconds = 1.25;
  const clipCount = 100;
  const waitForClipMs = 800;
  const maxPendingAgeMs = 1400;
  const unavailable = "Spoken counts are unavailable. The on-screen count can continue.";
  const AudioContext = window.AudioContext || window.webkitAudioContext;
  const status = document.getElementById("live-audio-status");
  const retry = document.getElementById("live-audio-retry");
  const speech = window.speechSynthesis;
  let audio, buffer, bytes, decoding, playing, pending, wakeup, lastCount = 0;
  let activated = false;

  function feedback(message) {
    if (status) {
      status.textContent = message;
      status.hidden = !message;
    }
    if (retry) retry.hidden = !message;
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

  function loadClips() {
    if (buffer || decoding) return;
    if (!bytes) fetchClips();
    decoding = bytes.then(raw => raw && audio.decodeAudioData(raw))
      .then(decoded => {
        if (decoded?.duration >= clipCount * slotSeconds - .01) buffer = decoded;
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
    drain();
  }

  function playClip(number) {
    const source = audio.createBufferSource();
    source.buffer = buffer;
    source.connect(audio.destination);
    const cue = {stop: () => source.stop()};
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

  function drain() {
    clearTimeout(wakeup);
    if (!activated || playing || !pending) return;
    const {number, at} = pending;
    const age = performance.now() - at;
    if (age > maxPendingAgeMs) {
      pending = undefined;
      return;
    }
    const useClip = number <= clipCount && buffer && audio?.state === "running";
    if (number <= clipCount && !useClip && age < waitForClipMs && audio) {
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
    feedback(unavailable);
  }

  function start() {
    activated = true;
    if (AudioContext) {
      try {
        if (!audio || audio.state === "closed") audio = new AudioContext();
        const resume = audio.resume();
        loadClips();
        Promise.resolve(resume).then(() => {
          if (audio.state === "running" && buffer) feedback("");
          drain();
        }).catch(drain);
      } catch {
        // A supported, local system voice may still speak when Web Audio is unavailable.
      }
    }
    drain();
  }

  function count(number) {
    if (!Number.isSafeInteger(number) || number <= lastCount) return;
    lastCount = number;
    if (!activated) return;
    pending = {number, at: performance.now()};
    drain();
  }

  function stopCue(cue) {
    if (playing !== cue) return;
    playing = undefined;
    clearTimeout(cue.deadline);
    try { cue.stop(); } catch {}
    drain();
  }

  function pause() {
    pending = undefined;
    clearTimeout(wakeup);
    if (playing) stopCue(playing);
  }

  function reset(baseline = 0) {
    pause();
    lastCount = Number.isSafeInteger(baseline) && baseline >= 0 ? baseline : 0;
  }

  if (AudioContext) fetchClips();
  retry?.addEventListener("click", start);
  window.ptLiveCount = Object.freeze({start, count, pause, reset});
})();
