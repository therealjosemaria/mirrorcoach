"""Development-only local landmark API. Bind to LAN explicitly for iPhone tests."""
import hmac
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4
from .engine import CurlSession
from .pose import Pose
from .storage import save_summary


class CoachServer(ThreadingHTTPServer):
    def __init__(self, address, db, token):
        super().__init__(address, Handler)
        self.db = db
        self.token = token
        self.sessions = {}
        self.lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass  # Do not log exercise data or credentials.

    def reply(self, status, data):
        body = json.dumps(data, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.connection.settimeout(5)
        if not hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + self.server.token):
            self.reply(401, {"error": "unauthorized"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16384:
                raise ValueError("body must be between 1 and 16384 bytes")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("body must be an object")
            with self.server.lock:
                result = self.dispatch(data)
            self.reply(200, result)
        except (ValueError, TypeError, KeyError) as error:
            self.reply(400, {"error": str(error)})
        except OSError:
            self.reply(503, {"error": "local storage or connection unavailable"})

    def dispatch(self, data):
        if self.path == "/sessions":
            # A bounded single-device prototype; finish removes active state.
            if len(self.server.sessions) >= 16:
                raise ValueError("finish an existing session before starting another")
            sid = str(uuid4())
            session = CurlSession(data.get("target", 10), counts_only=data.get("counts_only", False))
            self.server.sessions[sid] = session
            return {"session_id": sid}
        parts = self.path.strip("/").split("/")
        if len(parts) != 3 or parts[0] != "sessions" or parts[2] not in ("frame", "finish"):
            raise ValueError("unknown endpoint")
        sid, operation = parts[1:]
        session = self.server.sessions.get(sid)
        if session is None:
            raise ValueError("unknown or finished session")
        if operation == "frame":
            result = session.process(Pose.parse(data))
            if session.done:
                save_summary(self.server.db, sid, {"exercise": "dumbbell_curl", "reps": session.reps,
                                                 "target": session.target, "completed": True})
            return result
        result = {"exercise": "dumbbell_curl", "reps": session.reps, "target": session.target,
                  "completed": session.done}
        save_summary(self.server.db, sid, result)
        del self.server.sessions[sid]
        return result


def serve(host, port, db):
    token = secrets.token_urlsafe(24)
    server = CoachServer((host, port), db, token)
    print(f"Development landmark service: http://{host}:{server.server_port}", flush=True)
    print(f"Pairing token (this process only): {token}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
