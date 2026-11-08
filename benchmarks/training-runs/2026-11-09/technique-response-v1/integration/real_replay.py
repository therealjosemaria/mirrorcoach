#!/usr/bin/env python3
"""Execute cached adapter -> session -> causal queue checks, without audio."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT))

from mirrorcoach.hip_response import assess as hip_assess
from mirrorcoach.stance_response import assess as stance_assess
from mirrorcoach.torso_response import assess_regions
from mirrorcoach.technique_session import TechniqueSession, LiveCueQueue


def load(path):
    return json.loads((ROOT / path).read_text())


DURATIONS = {}


def simulate(name, context, observations):
    session = TechniqueSession()  # Frozen default stable2, no fast-path override.
    queue = LiveCueQueue()
    trace, starts, offered = [], [], []
    for timestamp, assessment in observations:
        packet = session.observe(timestamp, context_id=context, assessments=[assessment],
                                 activity="active", attempt_id="same_observed_set")
        if packet["invalidate_all"]:
            queue.invalidate(reason="explicit_source_person_view_context")
        for component in packet["invalidate_components"]:
            queue.invalidate(component=component, reason="changed_or_missing_component_evidence")
        for event in packet["events"]:
            assert event["evidence"]["source_ids"]
            assert event["evidence"]["evidence_id"]
            estimated = max(1., .3 + len(event["message"].split()) / 2.5)
            duration = DURATIONS[event["message"]] if DURATIONS else estimated
            queue.offer(event, duration_seconds=duration)
            offered.append(event)
        started = queue.poll(timestamp, context_id=context)
        if started:
            assert started["start"] >= started["evidence_time"]
            ack = session.acknowledge(started["id"], started_at=started["start"])
            assert ack
            starts.append(dict(started, playback_start_acknowledged=ack,
                               duration_origin="measured_offline_Michael_PCM" if DURATIONS else "estimated_text_length_not_synthesized_audio"))
        trace.append(dict(source_pts_seconds=timestamp, input_assessment=assessment,
                          session_packet=packet, queue_start=started))
    assert not queue.pending  # These real cases deliver while context remains active.
    for previous, following in zip(starts, starts[1:]):
        assert following["start"] >= previous["end"] + queue.pause
    return dict(session_name=name, context_id=context, context_origin="supplied_source_person_view",
                native_source_clock=True, stable_samples=session.stable,
                trace=trace, offered_events=offered, actual_queue_starts=starts,
                discarded=queue.discarded)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--durations',type=Path,help='Optional completed synthesis manifest; default estimated run preserved')
    args=parser.parse_args()
    if args.durations:
        DURATIONS.update({r['text']:r['duration_seconds'] for r in json.loads(args.durations.read_text())['phrases']})
    base = "benchmarks/training-runs/2026-11-09/technique-response-v1"
    paths = [base + "/stance/REPLAY.json", base + "/hips/REPLAY.json",
             base + "/torso/RETAINED_CONTEXT_REPLAY.json",
             "benchmarks/training-runs/2026-11-04/four-component-measurement-v2/MEASUREMENTS.json",
             "benchmarks/training-runs/2026-11-05/visible-leg-lock-v1/REPLAY.json",
             "benchmarks/training-runs/2026-11-04/hip-practice-baseline-v1/CONTRACT.json"]
    protected = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}
    stance_expected = load(paths[0])
    # Original measurements supply additional independently cached setup samples,
    # rather than repeating the same54.4 frame under new identities.
    measurements = {r["source_pts_seconds"]: r for r in load(paths[3])["samples"]}
    stance_observations = []
    for timestamp in (49., 50., 54., 54.2, 54.4, 58.4, 58.6, 58.8):
        row = measurements[timestamp]
        ratio = row["stance"]["relative_ratio"]
        admitted = timestamp <= 54.4
        assessment = stance_assess(ratio, reference_id="Healthfx-front55.2-selected-width",
                                   evidence_id=row["id"], placement_confirmed=admitted)
        expected = next((r["actual"] for r in stance_expected["real_cases"]
                         if r["source_time"] == timestamp), None)
        if expected:
            assert assessment == expected
        stance_observations.append((timestamp, assessment))
    front = simulate("Healthfx — front setup and stance adjustment",
                     "Healthfx:same_foreground_demonstrator:bodyweight_squat:front_setup",
                     stance_observations)
    assert [e["message"] for e in front["actual_queue_starts"]] == [
        "Move your feet a little farther apart.", "That's it. Keep your feet there."]
    assert len([e for e in front["offered_events"] if e["outcome"] == "adjustment"]) == 1
    assert all(not r["session_packet"]["events"] for r in front["trace"]
               if r["source_pts_seconds"] >= 54.4)

    retained = load(paths[2])
    torso_observations = []
    for row in retained["retained_cue_evidence"]:
        old = row["response"]
        reference = dict(id=old["reference_id"], exercise="bodyweight_squat",
                         view_context="healthfx_fixed_nearside_image_left",
                         position_context="known_squat_compatible_reference_context",
                         accepted_intervals=old["accepted_intervals"])
        current = assess_regions(row["bank_prediction"]["measured_degrees"], reference,
                                 evidence_id=old["evidence_id"],
                                 view_context=reference["view_context"],
                                 position_context=reference["position_context"])
        assert current == old
        torso_observations.append((row["source_pts_seconds"], current))
    torso = simulate("Healthfx — retained fitted-reference torso",
                     "Healthfx:same_foreground_demonstrator:bodyweight_squat:near_side",
                     torso_observations)
    assert [e["message"] for e in torso["actual_queue_starts"]] == ["Good, keep your chest up."]

    locked = load(paths[4])
    hip_measurements = {r["source_seconds"]: r["measurement"] for r in locked["sequence"]}
    hip_expected = load(paths[1])
    hip_observations = []
    for timestamp in (4., 4.2, 4.4, 4.6):
        current = hip_assess(hip_measurements[3.6], hip_measurements[timestamp],
                             facing="image_right", phase="lowering", context_compatible=True,
                             reference_id="PureGym-locked-direction-v1", evidence_id=f"PureGym-{timestamp}")
        expected = next(r["result"] for r in hip_expected["real_cases"]
                        if r["case_id"] == f"PureGym-{timestamp}")
        assert current == expected
        hip_observations.append((timestamp, current))
    hips = simulate("PureGym — same-person locked-leg hip movement",
                    "PureGym:same_demonstrator:right_locked_leg:bodyweight_squat:side_lowering",
                    hip_observations)
    assert [e["message"] for e in hips["actual_queue_starts"]] == ["Good, hips back."]

    # Do not combine unrelated positive recordings to manufacture stable2.
    contract = load(paths[5])
    healthfx_case = next(c for c in contract["cases"] if c["id"] == "HF_FOLLOW")
    hip_raw_paths = healthfx_case["paths"]
    for path in hip_raw_paths:
        protected[path] = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    first, second = [load(p)["measurement"] for p in hip_raw_paths]
    single = hip_assess(first, second, facing=contract["facing"], phase="lowering",
                        reference_id="hip-practice-direction-v1", evidence_id="HF_FOLLOW",
                        context_compatible=True)
    isolated = simulate("Healthfx — isolated hip window (not pooled)",
                        "Healthfx:same_demonstrator:single_side_lowering_window",
                        [(healthfx_case["source_seconds"][1], single)])
    assert isolated["trace"][0]["session_packet"]["states"]["hips"]["state"] == "awaiting_confirmation"
    assert not isolated["actual_queue_starts"]
    sessions = [front, torso, hips, isolated]
    for item in sessions:
        assert not item["trace"][0]["session_packet"]["events"]
    assert all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == sha
               for p, sha in protected.items())
    output = dict(passed=True, new_pose_calls=0, refits=0, training=0,
                  audio_produced=False, phrase_audio_synthesized_separately=bool(DURATIONS),
                  queue_durations="Measured offline Michael PCM durations" if DURATIONS else "Explicit text-length estimates, not measured synthesis/playback",
                  playback_note="Queue starts and acknowledgements simulated; no human or physical speaker playback claimed",
                  sessions=sessions, supplied_context="Person/view/exercise/placement/phase admission from prior evidence; not automatic recognition",
                  source_clock_note="Separate demonstrations/contexts are independent sessions; do not concatenate native source times as one set",
                  torso_reference_note="Per-query intervals may change with neighbours; their movement alone cannot support physical progress claims",
                  actual_started_cues=sum(len(x["actual_queue_starts"]) for x in sessions),
                  actual_cue_text=[e["message"] for s in sessions for e in s["actual_queue_starts"]],
                  preserved_sha256=protected, old_jitter_generates_no_fresh_correction=True,
                  real_correction_ground_truth="Existing admitted Healthfx narrow setup only; no new real hip/torso corrective accuracy claim")
    (HERE / ("ACTUAL_REPLAY_MEASURED_AUDIO.json" if DURATIONS else "ACTUAL_REPLAY.json")).write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")
    print(json.dumps({k: output[k] for k in ("passed", "actual_started_cues", "actual_cue_text", "audio_produced", "new_pose_calls")}))


if __name__ == "__main__":
    main()
