"""Ordered existing-source hip pose packets; no foot-direction evaluation."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORDER = ["B1-PSPaVhFs", "iiKn5FiVUjI", "3gqTBy0KlxM", "BADXwVRkyO8", "B5qiRNa2BBM"]
CONFIG = dict(static_image_mode=True, model_complexity=1, smooth_landmarks=False,
              enable_segmentation=False, min_detection_confidence=.5)
ASSETS = {
    "modules/pose_landmark/pose_landmark_full.tflite": "e9a5c5cb17f736fafd4c2ec1da3b3d331d6edbe8a0d32395855aeb2cdfd64b9f",
    "modules/pose_detection/pose_detection.tflite": "9ba9dd3d42efaaba86b4ff0122b06f29c4122e756b329d89dca1e297fd8f866c",
}


def validate(plan, root=ROOT):
    source = plan["source_id"]
    if source not in ORDER:
        raise ValueError("Source outside frozen hip batch")
    if not json.loads(Path(plan["preservation_report"]).read_text())["passed"]:
        raise ValueError("Protected regression; stop")
    for previous in ORDER[:ORDER.index(source)]:
        path = root / ("SCORE-" + previous + ".json")
        if not path.exists():
            raise ValueError("Previous source unresolved")
        result = json.loads(path.read_text())
        ineligible = result.get("status") == "ineligible" and result.get("new_pose_calls") == 0
        if not result.get("passed") and not ineligible:
            raise ValueError("Previous source failed; stop")
    if not 0 < plan["frames"] <= 75 or plan["hz"] != 5:
        raise ValueError("Frozen75frame/5Hz bounds required")
    times, indices = plan["source_times"], plan["selected_frame_indices"]
    if len(times) != plan["frames"] or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("Increasing exact source times required")
    if not indices or indices != sorted(set(indices)) or any(type(i) is not int or not 0 <= i < plan["frames"] for i in indices):
        raise ValueError("Frozen eligible input indices required")
    if hashlib.sha256(Path(plan["video"]).read_bytes()).hexdigest() != plan["video_sha256"]:
        raise ValueError("Packet changed")
    for path, expected in plan["locked_files"].items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != expected:
            raise ValueError("Frozen input changed: " + path)
    return source


def run(plan_path, private_output):
    plan = json.loads(Path(plan_path).read_text())
    source = validate(plan)
    output_path = Path(private_output)
    if output_path.name != source + "-poses.jsonl":
        raise ValueError("One exclusive ledger per source required")
    used = sum(json.loads(line)["type"] == "call_reserved"
               for path in output_path.parent.glob("*-poses.jsonl") for line in path.read_text().splitlines())
    selected = set(plan["selected_frame_indices"])
    if used + len(selected) > 375:
        raise ValueError("Hip batch call cap exceeded")
    with output_path.open("x") as output:
        import cv2
        import mediapipe as mp
        if mp.__version__ != "0.10.21":
            raise ValueError("Exact existing runtime required")
        for path, expected in ASSETS.items():
            if hashlib.sha256((Path(mp.__file__).parent / path).read_bytes()).hexdigest() != expected:
                raise ValueError("Existing pose model changed")
        with mp.solutions.pose.Pose(**CONFIG) as detector:
            capture = cv2.VideoCapture(plan["video"])
            try:
                for index in range(plan["frames"]):
                    ok, bgr = capture.read()
                    if not ok:
                        raise ValueError("Frozen packet frame missing; no retry")
                    if index not in selected:
                        continue
                    output.write(json.dumps(dict(type="call_reserved", source_id=source, frame=index)) + "\n")
                    output.flush()
                    pose = detector.process(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
                    points = ([[p.x, p.y, p.z, p.visibility] for p in pose.pose_landmarks.landmark]
                              if pose.pose_landmarks else None)
                    output.write(json.dumps(dict(type="pose", source_id=source, frame=index,
                        source_seconds=plan["source_times"][index], size=[bgr.shape[1], bgr.shape[0]],
                        image_points=points), allow_nan=False) + "\n")
                    output.flush()
                if capture.read()[0]:
                    raise ValueError("Unexpected extra frame; not inferred")
            finally:
                capture.release()
    return dict(source_id=source, new_pose_calls=len(selected), retries=0, training_updates=0,
                private_ledger_sha256=hashlib.sha256(output_path.read_bytes()).hexdigest())


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", required=True)
    p.add_argument("--private-output", required=True)
    p.add_argument("--summary", required=True)
    args = p.parse_args()
    value = run(args.plan, args.private_output)
    with Path(args.summary).open("x") as f:
        json.dump(value, f, indent=2)
    print(json.dumps(value))
