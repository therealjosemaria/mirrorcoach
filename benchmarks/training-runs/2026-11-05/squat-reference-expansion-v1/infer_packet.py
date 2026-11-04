"""One bounded pass of frozen compressed test packets; poses remain private."""
import hashlib
import json
from pathlib import Path


CONFIG = dict(static_image_mode=True, model_complexity=1, smooth_landmarks=False,
              enable_segmentation=False, min_detection_confidence=.5)
ASSETS = {
    "modules/pose_landmark/pose_landmark_full.tflite": "e9a5c5cb17f736fafd4c2ec1da3b3d331d6edbe8a0d32395855aeb2cdfd64b9f",
    "modules/pose_detection/pose_detection.tflite": "9ba9dd3d42efaaba86b4ff0122b06f29c4122e756b329d89dca1e297fd8f866c",
}


def validate_plan(plan):
    cases = plan["cases"]
    if len(cases) != 2 or [x["source_id"] for x in cases] != ["l83R5PblSMA", "Ul2idJKmpAc"]:
        raise ValueError("Only the frozen early pair is admitted")
    for case in cases:
        if not 0 < case["frames"] <= 150 or case["hz"] != 5:
            raise ValueError("Fixed five-Hz packet within150frame cap required")
        times = case["source_times"]
        if len(times) != case["frames"] or any(b <= a for a, b in zip(times, times[1:])):
            raise ValueError("Exact strictly increasing native source time map required")
        path = Path(case["video"])
        if hashlib.sha256(path.read_bytes()).hexdigest() != case["sha256"]:
            raise ValueError("Packet hash mismatch")
    if sum(x["frames"] for x in cases) > 300:
        raise ValueError("Early pair call cap exceeded")
    return cases


def run(plan_path, private_output):
    plan = json.loads(Path(plan_path).read_text())
    cases = validate_plan(plan)
    private_output = Path(private_output)
    # Exclusive output reserves this run before a constructor or image call.
    with private_output.open("x") as output:
        import cv2
        import mediapipe as mp
        if mp.__version__ != "0.10.21":
            raise ValueError("Exact existing runtime required")
        for name, expected in ASSETS.items():
            path = Path(mp.__file__).parent / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError("Model asset changed")
        count = 0
        with mp.solutions.pose.Pose(**CONFIG) as detector:
            for case in cases:
                capture = cv2.VideoCapture(case["video"])
                try:
                    for index in range(case["frames"]):
                        ok, bgr = capture.read()
                        if not ok:
                            raise ValueError("Frozen frame unavailable; no retry")
                        output.write(json.dumps(dict(type="call_reserved", source_id=case["source_id"],
                                                     frame=index, call=count + 1)) + "\n")
                        output.flush()
                        count += 1
                        pose = detector.process(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
                        def points(value):
                            return [[p.x, p.y, p.z, p.visibility] for p in value.landmark] if value else None
                        row = dict(type="pose", source_id=case["source_id"], frame=index,
                                   source_seconds=case["source_times"][index],
                                   size=[bgr.shape[1], bgr.shape[0]],
                                   image_points=points(pose.pose_landmarks),
                                   world_points=points(pose.pose_world_landmarks))
                        output.write(json.dumps(row, allow_nan=False) + "\n")
                        output.flush()
                    if capture.read()[0]:
                        raise ValueError("Unexpected extra frame; no inference on it")
                finally:
                    capture.release()
    return dict(new_pose_calls=count, retries=0, training_updates=0,
                private_output_sha256=hashlib.sha256(private_output.read_bytes()).hexdigest())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--private-output", required=True)
    parser.add_argument("--summary", required=True)
    args = parser.parse_args()
    result = run(args.plan, args.private_output)
    with Path(args.summary).open("x") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result))
