"""Offline intent inference for the Mac voice worker."""

from contextlib import contextmanager
from http.client import HTTPConnection
import json
from socket import socket
import subprocess
from time import monotonic, sleep


@contextmanager
def local_model(binary, checkpoint, log):
    with socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    command = [str(binary), "-m", str(checkpoint), "--offline", "--host", "127.0.0.1", "--port", str(port),
               "--jinja", "--chat-template-kwargs", '{"enable_thinking":false}', "--reasoning-budget", "0",
               "-c", "2048", "-np", "1", "-t", "4", "-tb", "4", "-ngl", "99", "--device", "MTL0", "--no-webui"]
    with log.open("x") as handle, subprocess.Popen(command, stdout=handle, stderr=handle) as process:
        try:
            deadline = monotonic() + 30
            while monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError("Local voice model stopped before readiness")
                try:
                    if model_request(port, "GET", "/health").get("status") == "ok":
                        break
                except OSError:
                    pass
                sleep(.1)
            else:
                raise TimeoutError("Local voice model load timed out")
            yield port
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def model_request(port, method, route, payload=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=4)
    try:
        connection.request(method, route, json.dumps(payload) if payload is not None else None,
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        return json.loads(response.read())
    finally:
        connection.close()


def mini_intent(port, text, workout):
    # Keep the previously benchmarked Mac intent vocabulary. The Pi's separate
    # readback and readiness stages remain authoritative for the transition.
    labels = ["change_plan", "read_back", "confirm", "resume", "stop", "clarify", "ignore_echo", "other"]
    instruction = ("You classify synthetic MirrorCoach workout utterances. Output only JSON matching the schema. "
                   "This is intent advice; a deterministic controller owns all state, revision checks, confirmation, "
                   "counts and echo rejection. change_plan: exact requested plan; preserve unmodified dimensions from "
                   "current plan. Ambiguous alternatives require clarify and null dimensions. read_back: request to "
                   "repeat plan; return current dimensions. confirm: user accepts a proposed plan; include explicitly "
                   "spoken dimensions, otherwise null. resume: user accepts a rest nudge or asks to continue; null "
                   "dimensions. stop: stop workout; null dimensions. Trainer-origin speech is ignore_echo; null "
                   "dimensions. Never count reps, start a workout, or execute actions. /no_think")
    schema = {"type": "object", "properties": {"intent": {"type": "string", "enum": labels},
                                                "sets": {"type": ["integer", "null"]},
                                                "reps": {"type": ["integer", "null"]}},
              "required": ["intent", "sets", "reps"], "additionalProperties": False}
    phase = "await_confirmation" if workout["stage"] == "waiting_plan" else "await_readiness"
    evidence = {"state": {"phase": phase, "plan": {"sets": workout["sets"], "reps": workout["reps"]},
                          "revision": workout["revision"]}, "source": "user", "utterance": text.removesuffix(".")}
    body = {"messages": [{"role": "system", "content": instruction},
                         {"role": "user", "content": json.dumps(evidence)}],
            "temperature": 0, "seed": 42, "max_tokens": 120, "chat_template_kwargs": {"enable_thinking": False},
            "response_format": {"type": "json_schema", "json_schema": {"name": "mirrorcoach_intent", "strict": True, "schema": schema}}}
    result = model_request(port, "POST", "/v1/chat/completions", body)
    raw = json.loads(result["choices"][0]["message"]["content"])
    if raw["intent"] == "change_plan":
        return {"kind": "propose", "sets": raw["sets"], "reps": raw["reps"]}
    if raw["intent"] in {"confirm", "resume"}:
        return {"kind": "ready" if phase == "await_readiness" else "confirm"}
    return {"kind": "clarify"}
