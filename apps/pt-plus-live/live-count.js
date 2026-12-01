(() => {
  "use strict";

  const slotSeconds = 1.25;
  const clipCount = 100;
  const waitForClipMs = 800;
  const maxPendingAgeMs = 1400;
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
    "Lift your chest a little.": "/coach-correction-torso.mp3",
  };
  const correctionClips = Object.create(null);
  const status = document.getElementById("live-audio-status");
  const caption = document.getElementById("live-coach-caption");
  const retry = document.getElementById("live-audio-retry");
  const checks = document.getElementById("live-audio-checks");
  const speech = window.speechSynthesis;
  let audio, buffer, bytes, decoding, playing, pending, pendingCorrection, wakeup, prepared, lastCount = 0;
  let lastCorrection = "", lastCorrectionAt = -Infinity;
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
    for (const [text, url] of Object.entries(correctionURLs)) {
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
    cue.release?.();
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

  function playMedia(blob, message = "", correctionText = "") {
    const url = URL.createObjectURL(blob);
    const cue = {
      stop: () => media.pause(),
      correction: !!correctionText,
      release() {
        media.onended = media.onerror = null;
        URL.revokeObjectURL(url);
      },
    };
    playing = cue;
    const fail = () => {
      if (playing !== cue) return;
      if (!correctionText) feedback(mediaUnavailable);
      stopCue(cue);
      if (correctionText && !playing && cameraRunning) showUnspokenCorrection(correctionText);
    };
    media.onended = () => { if (media.ended) finished(cue); };
    media.onerror = fail;
    cue.deadline = setTimeout(fail, correctionText ? 8000 : 1900);
    try {
      media.src = url;
      media.play().then(() => {
        if (playing === cue) {
          feedback(message);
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

  function playCorrection(text) {
    const clip = correctionClips[text];
    if (!clip) return false;
    if (media) return clip.blob ? playMedia(clip.blob, "", text) : false;
    if (!clip.buffer || audio?.state !== "running") return false;
    const source = audio.createBufferSource();
    source.buffer = clip.buffer;
    source.connect(audio.destination);
    const cue = {correction: true, webAudio: true, stop: () => source.stop()};
    source.onended = () => finished(cue);
    playing = cue;
    try { source.start(0); } catch { playing = undefined; return false; }
    if (caption) { caption.textContent = text; caption.hidden = false; }
    cue.deadline = setTimeout(() => stopCue(cue), (clip.buffer.duration + .5) * 1000);
    return true;
  }

  function drain() {
    clearTimeout(wakeup);
    if (!activated || playing) return;
    if (pendingCorrection) {
      const correction = pendingCorrection;
      pendingCorrection = undefined;
      if (performance.now() - correction.at <= maxPendingAgeMs) {
        let started = false;
        try { started = playCorrection(correction.text); } catch {}
        if (!started) { showUnspokenCorrection(correction.text); drain(); }
      } else {
        drain();
      }
      return;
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
    if (!activated) return;
    if (!playing?.correction) clearCaption();
    pending = {number, at: performance.now()};
    drain();
  }

  function correction(text) {
    if (!activated || !cameraRunning || typeof text !== "string") return;
    const clean = text.trim();
    if (!clean || clean.length > 140) return;
    const now = performance.now();
    if (clean === lastCorrection && now - lastCorrectionAt < 10000) return;
    lastCorrection = clean;
    lastCorrectionAt = now;
    pendingCorrection = {text: clean, at: now};
    // Correction speech takes precedence. Keep the visible count independent,
    // and discard an interrupted spoken count rather than replaying it late.
    if (playing && !playing.correction) stopCue(playing);
    drain();
  }

  function stopCue(cue) {
    if (playing !== cue) return;
    playing = undefined;
    clearTimeout(cue.deadline);
    if (cue.correction) clearCaption();
    try { cue.stop(); } catch {}
    cue.release?.();
    drain();
  }

  function pause() {
    cameraRunning = false;
    pending = undefined;
    pendingCorrection = undefined;
    clearTimeout(wakeup);
    clearCaption();
    if (playing) stopCue(playing);
    feedback("");
    if (checks) checks.open = false;
  }

  function reset(baseline = 0) {
    pause();
    lastCount = Number.isSafeInteger(baseline) && baseline >= 0 ? baseline : 0;
    lastCorrection = "";
    lastCorrectionAt = -Infinity;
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
  window.ptLiveCount = Object.freeze({start, cameraReady, count, correction, pause, reset});
})();
