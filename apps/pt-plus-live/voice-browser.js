(() => {
  const byId = id => document.getElementById(id);
  const enable = byId("enable");
  const test = byId("speaker-test");
  const mic = byId("mic-enable");
  const reply = byId("reply");
  const mute = byId("mute");
  const status = byId("voice-status");
  const listening = byId("listening-indicator");
  const detail = byId("voice-detail");
  const heard = byId("voice-heard");
  const plan = byId("voice-plan");
  const retryPlan = byId("retry-plan");
  const planHelp = byId("plan-voice-help");
  const spoken = byId("spoken-count");
  const ticket = document.querySelector('meta[name="voice-session"]').content;
  let audio, stream, node, moduleLoad, playback, prompt, timer, captureDeadline, queued;
  let mutePending, lastAutomaticPrompt;
  let epoch = 0, enabled = false, busy = false, requestAvailable = false;

  async function post(action, body = "", headers = {}) {
    const response = await fetch("/voice/" + action, {
      method: "POST", headers: {"X-Voice-Session": ticket, ...headers}, body,
      keepalive: action === "mute",
      signal: AbortSignal.timeout(action === "capture" ? 10000 : 8000),
    });
    if (!response.ok) {
      const error = Error((await response.json().catch(() => ({}))).message || "Voice route unavailable.");
      error.code = response.status;
      throw error;
    }
    return response;
  }

  async function state() {
    const response = await fetch("/voice/state", {cache: "no-store", signal: AbortSignal.timeout(3500)});
    if (!response.ok) throw Error("The Pi did not respond.");
    return response.json();
  }

  function openOutput() {
    if (!audio || audio.state === "closed") {
      const Context = window.AudioContext || window.webkitAudioContext;
      if (!Context) throw Error("This browser has no audio output support.");
      audio = new Context();
    }
    const output = audio;
    return Promise.race([
      output.resume(),
      new Promise((_, reject) => setTimeout(() => reject(Error("Audio output is still suspended.")), 2200)),
    ]).then(() => {
      if (output !== audio || output.state !== "running") throw Error("Audio output is inactive.");
      return output;
    });
  }

  function planHint(text) {
    if (planHelp.textContent !== text) planHelp.textContent = text;
    planHelp.hidden = !text;
  }

  function endRecording() {
    const recording = queued;
    queued = undefined;
    clearTimeout(captureDeadline);
    if (recording) node?.port.postMessage({type: "cancel", turn: recording.turn});
    stream?.getAudioTracks().forEach(track => { track.enabled = false; });
    if (listening) listening.hidden = true;
  }

  function closeInput() {
    if (queued) busy = false;
    endRecording();
    node?.disconnect();
    stream?.getTracks().forEach(track => track.stop());
    stream = node = undefined;
    mic.disabled = !enabled;
    reply.disabled = true;
  }

  function stop(message) {
    epoch += 1;
    clearTimeout(timer);
    window.ptCaptions?.clear();
    heard.textContent = "";
    heard.hidden = true;
    enabled = busy = requestAvailable = false;
    closeInput();
    try { playback?.stop(); } catch {}
    audio?.close().catch(() => {});
    audio = moduleLoad = playback = prompt = undefined;
    lastAutomaticPrompt = undefined;
    enable.disabled = test.disabled = false;
    mute.disabled = true;
    retryPlan.hidden = true;
    planHint("Voice is off. You can continue using the workout buttons.");
    status.textContent = message;
    mutePending = post("mute").catch(() => {});
    return mutePending;
  }

  async function playCue(cue, current) {
    busy = true;
    reply.disabled = test.disabled = true;
    status.textContent = "Playing coach audio…";
    let monitor, limit;
    let canceled = false;
    try {
      const incoming = await post("cue", String(cue.cue_id));
      const decoded = await audio.decodeAudioData(await incoming.arrayBuffer());
      if (current !== epoch) return;
      if (cue.framing) {
        const latest = await state();
        if (current !== epoch) return;
        if (latest.framing_playback !== cue.cue_id) {
          await post("cancel", String(cue.cue_id));
          return;
        }
      }
      if (audio.state !== "running") throw Error("Speaker playback was interrupted. Tap Enable coach audio again.");
      const source = audio.createBufferSource();
      playback = source;
      source.buffer = decoded;
      source.connect(audio.destination);
      let checking = false;
      monitor = setInterval(async () => {
        if (checking) return;
        checking = true;
        try {
          const latest = await state();
          const stale = cue.framing ? latest.framing_playback !== cue.cue_id
            : cue.purpose === "information" ? latest.stage !== cue.stage : latest.cue?.cue_id !== cue.cue_id;
          if (playback === source && stale) {
            canceled = true;
            source.stop();
          }
        } catch {} finally { checking = false; }
      }, 300);
      await new Promise((resolve, reject) => {
        source.onended = resolve;
        source.start();
        window.ptCaptions?.show(cue.cue_id, cue.text);
        limit = setTimeout(() => reject(Error("Speaker playback did not finish.")), decoded.duration * 1000 + 2200);
      });
      if (current !== epoch) return;
      playback = undefined;
      await post(canceled ? "cancel" : "ended", String(cue.cue_id));
    } catch (error) {
      if (current !== epoch) return;
      try { playback?.stop(); } catch {}
      playback = undefined;
      await post("cancel", String(cue.cue_id)).catch(() => {});
      if (error.code !== 409) throw error;
    } finally {
      window.ptCaptions?.clear(cue.cue_id);
      clearInterval(monitor);
      clearTimeout(limit);
      if (current === epoch) {
        busy = false;
        test.disabled = false;
      }
    }
  }

  async function poll(current) {
    if (!enabled || current !== epoch) return;
    try {
      const latest = await state();
      if (current !== epoch) return;
      plan.textContent = latest.plan ? "Saved plan · " + latest.plan.join(" × ") : "";
      if (queued && (queued.prompt !== latest.prompt || latest.cue || audio?.state !== "running")) {
        endRecording();
        busy = false;
        detail.textContent = "That reply window closed. You can use the workout buttons.";
      }
      retryPlan.hidden = latest.stage !== "waiting_plan" || !node || busy || !!latest.cue
        || (!!latest.prompt && latest.prompt !== lastAutomaticPrompt);
      if (latest.stage === "waiting_plan" && node && latest.cue && !busy) {
        planHint("Wait for “Listening — speak now,” then say your sets and reps.");
      }
      if (!busy) {
        if (prompt && !latest.prompt && !latest.cue && !latest.started) {
          detail.textContent = "The reply window closed. You can still tap Continue without voice.";
        }
        prompt = latest.prompt;
        requestAvailable = latest.can_request_reply;
        const startAutomatically = !!node && latest.automatic_reply && prompt !== lastAutomaticPrompt;
        const automaticAttempted = prompt && prompt === lastAutomaticPrompt;
        const readyToSpeak = !!node && !startAutomatically && (prompt && !automaticAttempted || requestAvailable);
        reply.disabled = !readyToSpeak;
        reply.textContent = prompt ? (latest.automatic_reply ? "Reply manually" : "Tap to reply") : "Speak to coach";
        if (latest.cue) await playCue(latest.cue, current);
        else if (startAutomatically) {
          lastAutomaticPrompt = prompt;
          await beginReply(prompt, true);
        }
        else if (automaticAttempted) status.textContent = "Reply window closed. Use the workout buttons if needed.";
        else status.textContent = latest.finish_pending && !readyToSpeak ? "Use Finish workout to confirm, or keep going." :
          prompt ? (node ? "Tap to reply, then speak." : "Enable the microphone to reply, or use the workout buttons.") :
          "Coach audio is on.";
      }
      if (current === epoch) timer = setTimeout(() => poll(current), 180);
    } catch (error) {
      if (current === epoch) stop(error.message + " Use the workout buttons if needed.");
    }
  }

  async function enableVoice(cameraReady) {
    if (enabled || enable.disabled) return;
    const current = ++epoch;
    enable.disabled = test.disabled = true;
    detail.textContent = "";
    let phase = "Speaker";
    try {
      // Resume output inside the camera click before awaiting browser permissions.
      await openOutput();
      if (current !== epoch) return;
      if (cameraReady && !(await cameraReady.catch(() => false))) return;
      await mutePending;
      if (current !== epoch) return;
      phase = "Coach connection";
      status.textContent = "Connecting to the coach…";
      await post("enable");
      if (current !== epoch) return;
      enabled = true;
      mute.disabled = mic.disabled = test.disabled = false;
      post("count", spoken.checked ? "on" : "off").catch(() => {});
      if (cameraReady) await enableMicrophone();
      if (current === epoch) poll(current);
    } catch (error) {
      if (current === epoch) stop(phase + " unavailable. " + error.message);
    }
  }

  window.ptVoice = {startWithCamera: enableVoice};
  enable.addEventListener("click", () => enableVoice());

  test.addEventListener("click", async () => {
    if (busy) return;
    test.disabled = true;
    detail.textContent = "Playing a short test tone…";
    try {
      const output = await openOutput();
      const tone = output.createOscillator(), gain = output.createGain();
      const start = output.currentTime;
      tone.frequency.value = 660;
      gain.gain.setValueAtTime(0, start);
      gain.gain.linearRampToValueAtTime(.1, start + .02);
      gain.gain.linearRampToValueAtTime(0, start + .25);
      tone.connect(gain).connect(output.destination);
      tone.start(start);
      tone.stop(start + .27);
      detail.textContent = "Test tone sent. If you heard nothing, check media volume and the selected audio output.";
    } catch (error) {
      detail.textContent = "Speaker test failed. " + error.message;
    } finally {
      test.disabled = false;
    }
  });

  async function enableMicrophone() {
    if (!enabled || stream || mic.disabled) return;
    const current = epoch;
    mic.disabled = true;
    detail.textContent = "Waiting for microphone permission…";
    planHint("Allow microphone access to answer by voice.");
    let allowed;
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw Error("Microphone capture is unavailable in this browser.");
      if (!audio?.audioWorklet) throw Error("This browser cannot process microphone audio for the coach.");
      allowed = await navigator.mediaDevices.getUserMedia({
        audio: {channelCount: 1, echoCancellation: true, noiseSuppression: true}, video: false,
      });
      if (current !== epoch) return allowed.getTracks().forEach(track => track.stop());
      const track = allowed.getAudioTracks()[0];
      if (!track) throw Error("No microphone track was returned.");
      track.enabled = false;
      moduleLoad ??= audio.audioWorklet.addModule("/voice-worklet.js").catch(error => {
        moduleLoad = undefined;
        throw error;
      });
      await moduleLoad;
      if (current !== epoch) return allowed.getTracks().forEach(item => item.stop());
      node = new AudioWorkletNode(audio, "pt-voice-capture", {numberOfInputs: 1, numberOfOutputs: 1});
      const silence = audio.createGain();
      silence.gain.value = 0;
      audio.createMediaStreamSource(allowed).connect(node);
      node.connect(silence).connect(audio.destination);
      stream = allowed;
      track.addEventListener("ended", () => {
        if (current !== epoch) return;
        closeInput();
        detail.textContent = "Microphone disconnected. You can still hear the coach.";
        post("mic", "off").catch(() => {});
      }, {once: true});
      node.port.onmessage = async event => {
        if (current !== epoch || !queued || event.data?.turn !== queued.turn) return;
        const accepted = queued;
        endRecording();
        status.textContent = "Checking your reply…";
        try {
          const result = await (await post("capture", event.data.pcm, {
            "Content-Type": "application/octet-stream",
            "X-Voice-Prompt": accepted.prompt, "X-Voice-Turn": accepted.turn,
          })).json();
          if (current === epoch) {
            detail.textContent = result.warning || "";
            heard.textContent = result.heard ? "You · heard: " + result.heard : "";
            heard.hidden = !result.heard;
            if (result.stage === "waiting_plan" && result.warning) {
              planHint("I missed that. Tap Try voice again or continue without voice.");
            }
          }
        } catch (error) {
          if (current === epoch) detail.textContent = error.message + " You can still use the workout buttons.";
        } finally {
          if (current === epoch) busy = false;
        }
      };
      await post("mic", "on");
      if (current !== epoch) return;
      detail.textContent = "Microphone ready. Answer when you see ‘Listening — speak now’.";
      planHint("");
    } catch (error) {
      allowed?.getTracks().forEach(track => track.stop());
      if (current !== epoch) return;
      closeInput();
      detail.textContent = (error?.name === "NotAllowedError" ? "Microphone permission was denied." :
        "Microphone unavailable. " + error.message) + " Coach audio can still play.";
      planHint("The microphone is unavailable. Use Continue without voice, or retry in Coach audio and microphone.");
    }
  }

  mic.addEventListener("click", enableMicrophone);

  retryPlan.addEventListener("click", async () => {
    if (!enabled || !node || busy || retryPlan.disabled) return;
    const current = epoch;
    retryPlan.disabled = true;
    try {
      await post("retry-plan");
      if (current !== epoch) return;
      retryPlan.hidden = true;
      planHint("Wait for “Listening — speak now,” then say your sets and reps.");
    } catch {
      if (current === epoch) planHint("Voice is still busy. Try again shortly or use the workout buttons.");
    } finally {
      retryPlan.disabled = false;
    }
  });

  async function beginReply(openPrompt, automatic = false) {
    if (!enabled || !node || busy || (!openPrompt && !requestAvailable)) return;
    const current = epoch;
    const input = node;
    busy = true;
    reply.disabled = true;
    retryPlan.hidden = true;
    planHint("");
    detail.textContent = heard.textContent = "";
    heard.hidden = true;
    try {
      const token = openPrompt || (await (await post("request")).json()).prompt;
      const armed = await (await post("arm", "", {"X-Voice-Prompt": token,
        "X-Voice-Mode": automatic ? "automatic" : "manual"})).json();
      if (current !== epoch || node !== input || !stream) return;
      if (audio?.state !== "running") throw Error("Microphone audio is suspended");
      queued = {prompt: token, turn: armed.reply_turn};
      node.port.postMessage({type: "record", turn: armed.reply_turn});
      stream.getAudioTracks().forEach(track => { track.enabled = true; });
      if (listening) listening.hidden = false;
      status.textContent = "Listening — speak now";
      captureDeadline = setTimeout(() => {
        if (!queued || current !== epoch) return;
        endRecording();
        busy = false;
        detail.textContent = "No microphone audio arrived in time. Try the next prompt or use the workout buttons.";
      }, 4000);
    } catch (error) {
      if (current === epoch) {
        endRecording();
        detail.textContent = "That listening turn ended. Wait for the next prompt or use the workout buttons.";
      }
    } finally {
      if (current === epoch && !queued) busy = false;
    }
  }

  reply.addEventListener("click", () => beginReply(prompt));

  mute.addEventListener("click", () => stop("Coach audio and microphone are off."));
  spoken.addEventListener("change", () => {
    if (enabled) post("count", spoken.checked ? "on" : "off").catch(() => {});
  });
  window.addEventListener("pt-camera-stop", () => {
    if (enabled || enable.disabled) stop("Coach audio is off. You can still finish the workout.");
  });
  window.addEventListener("pagehide", () => { if (enabled || enable.disabled) stop("Coach audio is off."); });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && enabled) stop("Coach audio is off while the page is in the background.");
  });
})();
