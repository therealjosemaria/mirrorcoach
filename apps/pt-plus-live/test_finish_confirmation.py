"""Exercise the Pi workout and shared browser voice path without a device microphone."""

import unittest
from uuid import uuid4

from browser_voice import VoiceLane
from mirrorcoach.finish_intent import FINISH_PHRASES, FINISH_QUESTION, requests_finish
from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_service import SquatDevelopment
from phone_workout import LocalWorkout


class FinishConfirmationTest(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.sequence = 0
        self.transcript = ""
        self.pi = LocalWorkout(SquatDevelopment(clock=lambda: self.now, split_voice=True))
        self.lane = self.pi.voice = VoiceLane(self.pi, lambda _: self.transcript, self.no_model,
                                              lambda _: (b"fixture audio", 0))
        self.pi.call("preview", "relay", generation=str(uuid4()))
        self.pi.call("squatting", "control")
        self.pi.call("control/save-plan", "control", sets=2, reps=5, revision=1)
        for _ in range(6):
            self.frame(179)
        self.pi.call("control/begin", "control", sets=2, reps=5, revision=2)
        for angle, frames in ((179, 8), (68, 17), (179, 12)):
            for _ in range(frames):
                self.frame(angle)
        self.assertEqual(self.pi.status()["current_reps"], 1)
        self.lane.enable()

    def frame(self, angle):
        self.now += 1/12
        self.sequence += 1
        self.pi.call("frame", "relay", sequence=self.sequence, seconds=self.now, angle=angle, framed=True,
                     quality={part: check("green", "Synthetic observation") for part in FRAME_CHECKS})

    @staticmethod
    def no_model(*args):
        raise AssertionError("The phrase dictionary is deterministic")

    def hear(self, text, *, controlled=False, prompt=None):
        self.transcript = text
        prompt = prompt or self.lane.state()["prompt"]
        turn = self.lane.arm_reply(prompt)["reply_turn"] if controlled else None
        return self.lane.capture(prompt, b"\x01\x00" * 64, turn)

    def offer(self, text="Uh, I'm done, I'm done."):
        request = self.lane.open_request()
        as_heard = self.hear(text)
        self.assertEqual(as_heard["stage"], "active")
        self.assertIsNone(as_heard["prompt"])
        self.assertTrue(as_heard["finish_pending"])
        self.assertEqual(as_heard["cue"]["text"], FINISH_QUESTION)
        return request, as_heard["cue"]["cue_id"]

    def play(self, cue):
        self.lane.fetch_cue(cue)
        return self.lane.ended(cue)["prompt"]

    def test_dictionary_all_16(self):
        self.assertEqual(len(FINISH_PHRASES), 16)
        self.assertTrue(requests_finish("I finished three reps. Let’s call it a day."))
        self.assertTrue(requests_finish("Let's wrap up. I did six reps."))
        for phrase in FINISH_PHRASES:
            with self.subTest(phrase=phrase):
                self.assertTrue(requests_finish(f"Um, {phrase}."))
                self.lane.open_request()
                state = self.hear(phrase)
                self.assertEqual(state["cue"]["text"], FINISH_QUESTION)
                self.play(state["cue"]["cue_id"])
                self.hear("No, keep going.", controlled=True)
                self.assertEqual(self.pi.status()["current_reps"], 1)

    def test_negative_phrase_context(self):
        for phrase in ("I'm not done", "don't stop the workout", 'she said "let\'s wrap up"',
                       "I'm done with these reps", "I'm done with this set", "finish", "end",
                       "Coach asked did you want to finish your workout", "if we can finish now",
                       "let's wrap up after these squats", "I'm finished with my water",
                       "Should I end the workout?", "'let's wrap up'", "one more set", "", "music"):
            with self.subTest(phrase=phrase):
                self.assertFalse(requests_finish(phrase))

    def test_duplicate_early_and_bystander_yes_then_controlled_yes(self):
        request, cue = self.offer("I’m leaving")
        with self.assertRaises(ValueError):
            self.lane.open_request()
        with self.assertRaises(ValueError):
            self.hear("yes", prompt=request["prompt"])
        confirmation = self.play(cue)
        self.pi.call("phone-checks", "relay", checks={"microphone": check("green", "Enabled by trainee")})
        self.assertFalse(self.lane.state()["automatic_reply"])
        with self.assertRaisesRegex(ValueError, "requires the workout controls"):
            self.lane.arm_reply(confirmation, automatic=True)
        with self.assertRaises(ValueError):
            self.hear("yes", prompt=confirmation)
        self.assertEqual(self.pi.status()["current_reps"], 1)
        self.assertEqual(self.hear("YES.", controlled=True)["stage"], "stopped")
        self.assertEqual(self.pi.status()["current_reps"], 1)
        self.assertEqual(self.lane.state()["cue"]["text"], "Workout ended.")
        with self.assertRaises(ValueError):
            self.hear("yes", prompt=confirmation)

    def test_bystander_proposal_then_controlled_denial(self):
        _, cue = self.offer()
        self.play(cue)
        result = self.hear("No, keep going.", controlled=True)
        self.assertEqual(result["stage"], "active")
        self.assertFalse(result["finish_pending"])
        self.assertEqual(self.pi.status()["current_reps"], 1)

    def test_silence_and_expired_yes(self):
        _, cue = self.offer()
        prompt = self.play(cue)
        turn = self.lane.arm_reply(prompt)["reply_turn"]
        self.transcript = ""
        self.assertIn("warning", self.lane.capture(prompt, b"\x00\x00" * 64, turn))
        self.now += 8.1
        self.transcript = "yes"
        with self.assertRaises(ValueError):
            self.lane.capture(prompt, b"\x01\x00" * 64, turn)
        self.assertEqual(self.pi.status()["workout"]["stage"], "active")
        self.assertFalse(self.lane.state()["finish_pending"])

    def test_ambiguous_controlled_answer_and_explicit_button_fallback(self):
        _, cue = self.offer()
        self.play(cue)
        result = self.hear("yes maybe actually no", controlled=True)
        self.assertEqual(result["stage"], "active")
        self.assertTrue(result["finish_pending"])
        self.pi.call("control/finish", "control", revision=self.pi.status()["workout"]["revision"])
        self.assertEqual(self.pi.status()["workout"]["stage"], "stopped")

    def test_echo_and_noisy_transcript(self):
        for text in ('Did you want to finish your workout?', 'I\'m not done', '[music playing]'):
            self.lane.open_request()
            result = self.hear(text)
            self.assertEqual(result["stage"], "active")
            self.assertFalse(result["finish_pending"])

    def test_route_replacement_revokes_confirmation(self):
        _, cue = self.offer()
        prompt = self.play(cue)
        old_turn = self.lane.arm_reply(prompt)["reply_turn"]
        self.lane.mute()
        with self.assertRaises(ValueError):
            self.lane.capture(prompt, b"\x01\x00" * 64, old_turn)
        self.assertEqual(self.pi.status()["workout"]["stage"], "active")


if __name__ == "__main__":
    unittest.main()
