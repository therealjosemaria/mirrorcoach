"""Exercise the private development HTTP entry point and close it before exit."""

import argparse
from base64 import b64encode
from http.client import HTTPConnection
from io import BytesIO
import json
import os
import secrets
import subprocess
from threading import Thread
import time
from uuid import uuid4

from mirrorcoach.pi_squat_service import DevelopmentServer, SquatDevelopment


def request(port, method, path, body=None, token=None, origin=None):
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    if origin is not None:
        headers["Origin"] = origin
    connection = HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        connection.request(method, path, json.dumps(body) if body is not None else None, headers)
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def assert_status(test, code):
    status, data = test
    if status != code:
        raise AssertionError(f"Expected HTTP {code}, received {status}")
    return data


def image_path(port, token):
    from PIL import Image

    buffer = BytesIO()
    Image.new("RGB", (640, 360)).save(buffer, format="JPEG")
    frame = b64encode(buffer.getvalue()).decode()
    generation = str(uuid4())
    assert_status(request(port, "POST", "/v1/preview", {"generation": generation}, token), 200)
    timings = []
    origin = time.monotonic()
    for index in range(8):
        time.sleep(max(0, origin + index / 12 - time.monotonic()))
        before = time.monotonic()
        data = {"generation": generation, "sequence": index, "seconds": index / 12, "jpeg": frame}
        reply = json.loads(assert_status(request(port, "POST", "/v1/frame", data, token), 200))
        timings.append(round((time.monotonic() - before) * 1000, 2))
        assert reply["sequence"] == index and not reply["ready"] and not reply["events"]
    assert_status(request(port, "POST", "/v1/begin", {"generation": generation}, token), 400)
    print(json.dumps({"status": "pass", "frames": 8, "cadence_hz_requested": 12,
                      "type": "synthetic blank JPEG", "open_to_result_ms": timings,
                      "begin_blocked": True, "audio_events": 0}))


def main():
    parser = argparse.ArgumentParser()
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--wire")
    choice.add_argument("--pose-model")
    args = parser.parse_args()
    pose = None
    if args.pose_model:
        from mirrorcoach.pi_squat_pose import PiSquatPose

        pose = PiSquatPose(args.pose_model)
    token = secrets.token_urlsafe(32)
    try:
        with DevelopmentServer(0, token, SquatDevelopment(pose)) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_port
                assert b"Mirror PT" in assert_status(request(port, "GET", "/"), 200)
                assert_status(request(port, "GET", "/v1/status"), 401)
                assert_status(request(port, "POST", "/v1/probe", {"nonce": "00" * 16}, token,
                                      origin="https://fictional.invalid"), 403)
                if args.wire:
                    environment = {**os.environ, "MIRROR_PT_TEST_URL": f"http://127.0.0.1:{port}",
                                   "MIRROR_PT_TEST_TOKEN": token}
                    subprocess.run([args.wire], env=environment, check=True, timeout=12)
                else:
                    image_path(port, token)
            finally:
                server.shutdown()
                thread.join(timeout=2)
    finally:
        if pose is not None:
            pose.close()


if __name__ == "__main__":
    main()
