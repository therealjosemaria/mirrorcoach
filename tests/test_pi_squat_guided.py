import unittest
from uuid import uuid4

from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_intent import parse_prediction, validate_intent
from mirrorcoach.pi_squat_pose import pose_checks
from mirrorcoach.pi_squat_service import SquatDevelopment


class Exercise:
    def __init__(self):
        self.now = 0.0
        self.sequence = 0
        self.id = {"generation": str(uuid4())}
        self.app = SquatDevelopment(clock=lambda: self.now)
        self.call("preview")
        self.call("squatting")
        self.call("phone-checks", checks={"audio": check("green", "Test audio")})
        self.events = []
        self.frames(179, 4)

    def call(self, action, **data):
        return self.app.dispatch("/v1/" + action, {**self.id, **data})

    def reply(self, text, source="typed", revision=None, final=True, quality="clean", **data):
        revision = self.app.guided.revision if revision is None else revision
        return self.call("reply", text=text, source=source, revision=revision, final=final, quality=quality, **data)

    def voice(self, text, intent, **data):
        prompt = self.call("prompt")["workout"]["prompt_id"]
        return self.reply(text, source="on_device", intent=intent, prompt_id=prompt, **data)

    def frames(self, angle, size, evidence=None):
        quality = {name: check("green", "Test check") for name in FRAME_CHECKS}
        quality.update(evidence or {})
        for _ in range(size):
            self.now += 1/12
            self.sequence += 1
            status = self.call("frame", sequence=self.sequence, seconds=self.now,
                               angle=angle, framed=True, quality=quality)
            self.events.extend(status["events"])
        return status

    def rep(self):
        self.frames(179, 8)
        self.frames(65, 17)
        return self.frames(179, 12)


class GuidedTests(unittest.TestCase):
    def test_default_completion_and_early_restarts(self):
        run = Exercise()
        self.assertEqual((run.app.guided.sets, run.app.guided.reps), (4, 6))
        self.assertTrue(run.reply("Yes, I'm ready.")["started"])
        for step in range(4):
            for _ in range(6):
                result = run.rep()
            self.assertEqual(result["completed_sets"], [6]*(step+1))
            self.assertEqual(result["workout"]["stage"], "complete" if step == 3 else "rest")
            if step < 3:
                run.frames(179, 36)
                self.assertNotIn("Ready for the next set?", [event["text"] for event in run.events])
        run.now += 45
        self.assertEqual(run.call("tick")["events"], [])
        self.assertEqual(run.rep()["completed_sets"], [6, 6, 6, 6])

    def test_prompts_refusal_and_plan_revision(self):
        run = Exercise()
        self.assertEqual(run.reply("No, make it two sets of five.")["workout"]["revision"], 2)
        self.assertFalse(run.reply("yes", revision=1)["started"])
        self.assertFalse(run.reply("Yes, three sets of five.")["started"])
        self.assertFalse(run.reply("yes", source="on_device")["started"])
        run.call("prompt")
        run.now += 5.1
        self.assertFalse(run.reply("yes", source="on_device")["started"])
        with self.assertRaises(ValueError):
            run.call("prompt")
        run.frames(179, 4)
        run.call("prompt")
        self.assertFalse(run.reply("yes", source="on_device", quality="echo")["started"])
        self.assertFalse(run.reply("Yes, wait, not yet.")["started"])
        self.assertEqual(run.reply("No thank you.")["workout"]["stage"], "refused")
        self.assertEqual(run.rep()["current_reps"], 0)

    def test_quality_hysteresis_and_stale_video_preserve_counts(self):
        run = Exercise()
        run.reply("yes")
        run.rep()
        loss = {"landmarks": check("red", "Bring both feet into view.")}
        first = run.frames(179, 1, loss)
        second = run.frames(179, 1, loss)
        self.assertEqual(first["workout"]["checks"]["landmarks"]["state"], "green")
        self.assertEqual(second["workout"]["checks"]["landmarks"]["state"], "red")
        self.assertEqual([event["kind"] for event in second["events"]], ["quality"])
        self.assertEqual(run.frames(65, 20, loss)["current_reps"], 1)
        run.now += 1
        stale = run.call("tick")
        self.assertEqual(stale["workout"]["checks"]["video"]["state"], "red")
        self.assertEqual(stale["current_reps"], 1)
        self.assertEqual(stale["completed_sets"], [])
        self.assertEqual(run.rep()["current_reps"], 2)

    def test_voice_advice_is_constrained_by_evidence_revision_and_fresh_prompt(self):
        run = Exercise()
        confirmation = {"kind": "confirm"}
        plan = {"kind": "propose", "sets": 2, "reps": 5}
        old = run.call("prompt")["workout"]["prompt_id"]
        new = run.call("prompt")["workout"]["prompt_id"]
        self.assertNotEqual(old, new)
        self.assertFalse(run.reply("yes", source="on_device", intent=confirmation, prompt_id=old)["started"])
        self.assertFalse(run.reply("yes", source="on_device", prompt_id=new)["started"])
        self.assertFalse(run.voice("Yes, wait, not yet.", confirmation)["started"])
        self.assertFalse(run.voice('My coach said "yes".', confirmation)["started"])
        self.assertFalse(run.voice("Yes, I'm ready.", confirmation, quality="echo")["started"])
        self.assertEqual(run.voice("Two or three sets of five.", plan)["workout"]["revision"], 1)
        self.assertEqual(run.voice("Five reps, three sets.", plan)["workout"]["revision"], 1)
        changed = run.voice("Could we do five reps in two sets?", plan)
        self.assertEqual([event["text"] for event in changed["events"]], ["How about 2 sets of 5 squats?"])
        self.assertFalse(changed["started"])
        self.assertFalse(run.voice("Yes, four sets of six.", confirmation)["started"])
        stale = run.call("prompt")["workout"]["prompt_id"]
        run.now += 5.01
        run.frames(179, 4)
        self.assertFalse(run.reply("yes", source="on_device", intent=confirmation, prompt_id=stale)["started"])
        self.assertEqual(run.call("tick")["workout"]["prompt_id"], None)
        started = run.voice("Yes, two sets of five.", confirmation)
        self.assertTrue(started["started"])
        self.assertEqual(started["current_reps"], 0)
        self.assertEqual(run.voice("stop the workout", {"kind": "stop"})["workout"]["stage"], "stopped")

    def test_intent_prediction_shape_has_no_side_effect_fields(self):
        self.assertEqual(parse_prediction("PROPOSE 2 5\n"), {"kind": "propose", "sets": 2, "reps": 5})
        for invalid in ("PROPOSE 0 5", "CONFIRM\nBEGIN", "PROPOSE 9 5", "{\"kind\":\"confirm\"}"):
            self.assertIsNone(parse_prediction(invalid))
        self.assertIsNone(validate_intent({"kind": "propose", "sets": True, "reps": 5}))
        self.assertIsNone(validate_intent({"kind": "confirm", "current_reps": 100}))

    def test_voice_prompt_cannot_survive_readiness_loss_or_typed_override(self):
        run = Exercise()
        confirm = {"kind": "confirm"}
        first = run.call("prompt")["workout"]["prompt_id"]
        run.frames(179, 3, {"landmarks": check("red", "Missing foot")})
        recovered = run.frames(179, 4)
        self.assertIsNone(recovered["workout"]["prompt_id"])
        self.assertFalse(run.reply("yes", source="on_device", intent=confirm, prompt_id=first)["started"])
        second = run.call("prompt")["workout"]["prompt_id"]
        run.call("phone-checks", checks={"audio": check("red", "Output changed")})
        run.call("phone-checks", checks={"audio": check("green", "Output restored")})
        self.assertFalse(run.reply("yes", source="on_device", intent=confirm, prompt_id=second)["started"])
        third = run.call("prompt")["workout"]["prompt_id"]
        run.reply("hold on")
        self.assertFalse(run.reply("yes", source="on_device", intent=confirm, prompt_id=third)["started"])
        fourth = run.call("prompt")["workout"]["prompt_id"]
        self.assertTrue(run.reply("yes", source="on_device", intent=confirm, prompt_id=fourth)["started"])
        duplicate = run.reply("yes", source="on_device", intent=confirm, prompt_id=fourth)
        self.assertEqual(duplicate["events"], [])
        self.assertEqual(duplicate["current_reps"], 0)

    def test_guessed_feet_cannot_make_body_coverage_green(self):
        points = [(0.5, 0.45, 0.0, 0.99)] * 33
        points[31] = (0.45, 0.88, 0.0, 0.99)
        points[32] = (0.55, 0.88, 0.0, 0.99)
        raw = pose_checks(points)
        self.assertEqual(raw["landmarks"]["state"], "green")
        self.assertEqual(raw["body"]["state"], "unknown")
        measured = pose_checks(points, (0.1, 0.1, 0.9, 0.82))
        self.assertEqual(measured["body"]["state"], "red")


if __name__ == "__main__":
    unittest.main()
