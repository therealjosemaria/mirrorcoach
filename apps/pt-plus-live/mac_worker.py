"""Private loopback Mac worker. The Pi owns all session and speech decisions."""
from base64 import b64decode, b64encode
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, HTTPServer
import hmac
import json
from pathlib import Path
import sys


class MacClient:
    def __init__(self, port, token):
        self.port, self.token = port, token

    def request(self, action, value, *, timeout=8):
        if self.port is None:
            raise OSError("Optional replay voice is disabled")
        connection = HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            connection.request("POST", "/" + action, json.dumps(value),
                               {"Content-Type": "application/json", "Authorization": "Bearer " + self.token})
            response = connection.getresponse()
            if response.status != 200:
                raise OSError("Mac voice worker rejected the request")
            return json.loads(response.read(600_001))
        finally:
            connection.close()

    def available(self):
        try:
            response = self.request("health", {}, timeout=.4)
        except (OSError, HTTPException, ValueError):
            return False
        return isinstance(response, dict) and response.get("ready") is True

    def transcribe(self, pcm):
        return self.request("asr", {"pcm": b64encode(pcm).decode()})["text"]

    def transcribe_plan(self, pcm):
        return self.request("plan-asr", {"pcm": b64encode(pcm).decode()})["text"]

    def interpret(self, text, workout):
        state = {key: workout[key] for key in ("stage", "sets", "reps", "revision")}
        return self.request("intent", {"text": text, "workout": state})

    def synthesize(self, text):
        reply = self.request("tts", {"text": text})
        return b64decode(reply["wav"], validate=True), reply["duration"]


class WorkerHandler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        size = self.headers.get_all("Content-Length", [])
        provided = self.headers.get_all("Authorization", [])
        valid = (self.headers.get_all("Host") == [f"127.0.0.1:{self.server.server_port}"]
                 and len(provided) == 1 and hmac.compare_digest(provided[0], "Bearer " + self.server.token))
        code, result = 403, {}
        if valid:
            code = 400
            try:
                if (len(size) != 1 or not size[0].isdigit() or not 0 < int(size[0]) <= 216_000
                        or self.headers.get_all("Content-Type") != ["application/json"]
                        or self.headers.get("Transfer-Encoding") is not None):
                    raise ValueError()
                payload = json.loads(self.rfile.read(int(size[0])))
                result = self.server.work(self.path, payload)
                code = 200
            except Exception:
                result = {}
        data = json.dumps(result).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


def main():
    from browser_voice import cue_wave
    from local_voice_model import local_model, mini_intent
    from split_workout_voice import MAX_PCM_BYTES, WhisperPCM

    cfg = json.loads(sys.stdin.readline())
    with local_model(Path(cfg["llama"]), Path(cfg["checkpoint"]), Path(cfg["log"])) as model:
        whisper = WhisperPCM(cfg["whisper"])
        whisper(bytes(32_000))

        def work(action, body):
            if action == "/health" and body == {}:
                return {"ready": True}
            if action in {"/asr", "/plan-asr"}:
                pcm = b64decode(body["pcm"], validate=True)
                if not 0 < len(pcm) <= MAX_PCM_BYTES or len(pcm) % 2:
                    raise ValueError()
                return {"text": whisper(pcm, plan_reply=action == "/plan-asr")}
            text = body["text"]
            if not isinstance(text, str) or not 0 < len(text) <= 190:
                raise ValueError()
            if action == "/intent" and len(text) <= 100:
                return mini_intent(model, text, body["workout"])
            if action == "/tts":
                data, duration = cue_wave(text)
                return {"wav": b64encode(data).decode(), "duration": duration}
            raise ValueError()

        with HTTPServer(("127.0.0.1", cfg["port"]), WorkerHandler) as server:
            server.token, server.work = cfg["token"], work
            print("Mac voice worker ready", flush=True)
            server.serve_forever()


if __name__ == "__main__":
    main()
