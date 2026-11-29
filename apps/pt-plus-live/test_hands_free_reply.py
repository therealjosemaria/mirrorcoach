"""Prompt-scoped automatic replies share the normal Pi workout flow."""
from unittest import TestCase
from uuid import uuid4

from browser_voice import VoiceLane
from mirrorcoach.pi_squat_browser import PiRejected
from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_service import SquatDevelopment
from phone_workout import LocalWorkout


class HandsFreeReplyTest(TestCase):
    def setUp(self, *, auto_start=False):
        self.now = 0.
        self.sequence = 0
        self.transcript = ""
        self.intent = {}
        self.pi = LocalWorkout(SquatDevelopment(split_voice=True, clock=lambda: self.now,
                                               auto_start_voice_plan=auto_start))
        self.voice = self.pi.voice = VoiceLane(self.pi, lambda _: self.transcript, lambda *_: self.intent,
                                                lambda _: (b"coach cue", 0))
        self.pi.call("preview", "relay", generation=str(uuid4()))
        self.pi.call("squatting", "control")
        self.frames()
        self.voice.enable()

    def frames(self, *, cropped=False):
        for _ in range(5):
            self.now += .1
            self.sequence += 1
            quality = {part: check("green", "Visible") for part in FRAME_CHECKS}
            if cropped:
                quality["body"] = check("red", "Feet outside the image")
            self.pi.call("frame", "relay", seconds=self.now, sequence=self.sequence, angle=179., framed=True,
                         quality=quality)

    def play(self, purpose):
        cue = self.voice.state()["cue"]
        self.assertEqual(cue["purpose"], purpose)
        number = cue["cue_id"]
        self.voice.fetch_cue(number)
        self.assertIsNone(self.voice.state()["prompt"])
        return self.voice.ended(number)["prompt"]

    def enable_mic(self):
        self.pi.call("phone-checks", "relay", checks={"microphone": check("green", "Enabled by trainee")})

    def reply(self, prompt, transcript, intent):
        self.transcript, self.intent = transcript, intent
        turn = self.voice.arm_reply(prompt, automatic=True)["reply_turn"]
        self.assertFalse(self.voice.armed[3])
        return self.voice.capture(prompt, b"\x01\x00" * 64, turn)

    def test_plan_and_ready_each_require_a_fresh_played_question(self):
        self.assertFalse(self.voice.state()["automatic_reply"])
        offer = self.play("offer")
        with self.assertRaisesRegex(ValueError, "requires the workout controls"):
            self.voice.arm_reply(offer, automatic=True)
        self.enable_mic()
        self.assertTrue(self.voice.state()["automatic_reply"])
        saved = self.reply(offer, "Two sets of five.", {"kind": "propose", "sets": 2, "reps": 5})
        self.assertEqual(saved["plan"], (2, 5))
        self.assertFalse(saved["started"])
        self.assertIsNone(self.play("readback"))
        self.frames()
        ready = self.play("ready")
        self.assertNotEqual(ready, offer)
        self.assertTrue(self.reply(ready, "Yes, I'm ready.", {"kind": "ready"})["started"])
        with self.assertRaises(ValueError):
            self.voice.capture(ready, b"\x01\x00" * 64)

    def auto_reply(self, *, cropped=False, transcript="One set of three.", intent=None):
        self.setUp(auto_start=True)
        self.enable_mic()
        offer = self.play("offer")
        if cropped:
            self.frames(cropped=True)
        target = {"kind": "propose", "sets": 1, "reps": 3}
        return self.reply(offer, transcript, intent if intent is not None else target)

    def test_live_spoken_custom_and_default_start_without_readiness_prompt(self):
        for text, intent, plan in (
            ("One set of three.", {"kind": "propose", "sets": 1, "reps": 3}, (1, 3)),
            ("Yes.", {"kind": "confirm"}, (4, 6)),
        ):
            with self.subTest(text=text):
                state = self.auto_reply(transcript=text, intent=intent)
                self.assertEqual(state["plan"], plan)
                self.assertTrue(state["started"])
                self.assertIsNone(state["prompt"])
                self.assertEqual(state["cue"]["kind"], "plan")
                self.assertIsNone(self.pi.status()["workout"]["pending_playback"])

    def test_live_spoken_plan_waits_for_framing_even_if_voice_disconnects(self):
        state = self.auto_reply(cropped=True)
        self.assertEqual(state["plan"], (1, 3))
        self.assertFalse(state["started"])
        self.assertIsNone(state["cue"])
        self.assertTrue(self.pi.status()["workout"]["voice_start_pending"])
        self.voice.mute()
        self.now += 55
        self.frames()
        self.assertTrue(self.voice.state()["started"])
        self.assertFalse(self.pi.status()["workout"]["voice_start_pending"])

    def test_live_cancel_revokes_automatic_start(self):
        self.auto_reply(cropped=True)
        revision = self.pi.status()["workout"]["revision"]
        self.pi.call("control/finish", "control", revision=revision)
        self.frames()
        self.assertFalse(self.voice.state()["started"])
        self.assertEqual(self.voice.state()["stage"], "refused")
        self.assertFalse(self.pi.status()["workout"]["voice_start_pending"])

    def test_live_camera_replacement_revokes_automatic_start(self):
        self.auto_reply(cropped=True)
        self.pi.call("preview", "relay", generation=str(uuid4()))
        self.frames()
        self.assertFalse(self.voice.state()["started"])
        self.assertEqual(self.voice.state()["stage"], "waiting_plan")
        self.assertFalse(self.pi.status()["workout"]["voice_start_pending"])

    def test_live_bare_plans_do_not_require_a_negative_or_an_intent_model(self):
        for speech, plan in (
            ("One set, three reps.", (1, 3)),
            ("Three reps, one set.", (1, 3)),
            ("Just one set.", (1, 6)),
            ("Two sets of five.", (2, 5)),
            ("One set of two.", (1, 2)),
            ("No, make it one set of three.", (1, 3)),
        ):
            with self.subTest(speech=speech):
                state = self.auto_reply(transcript=speech, intent={"kind": "clarify"})
                self.assertTrue(state["started"])
                self.assertEqual(state["plan"], plan)

    def test_setup_retry_replaces_expired_prompt_and_accepts_one_set_of_two(self):
        self.setUp(auto_start=True)
        self.enable_mic()
        original = self.play("offer")
        self.now += 6
        self.assertFalse(self.voice.state()["started"])
        self.assertEqual(self.voice.retry_plan()["cue"]["purpose"], "clarify")
        with self.assertRaises(PiRejected):
            self.voice.retry_plan()
        fresh = self.play("clarify")
        self.assertNotEqual(fresh, original)
        with self.assertRaisesRegex(ValueError, "No fresh listening window"):
            self.voice.arm_reply(original, automatic=True)
        self.frames()
        result = self.reply(fresh, "One set of two.", {"kind": "clarify"})
        self.assertTrue(result["started"])
        self.assertEqual(result["plan"], (1, 2))
        with self.assertRaises(PiRejected):
            self.voice.retry_plan()

    def test_setup_retry_requires_enabled_microphone(self):
        self.play("offer")
        with self.assertRaises(PiRejected):
            self.voice.retry_plan()

    def test_live_ambiguous_and_unwitnessed_plans_do_not_start(self):
        for speech in ("One set of three or four.", "I did one set.", "One.", "Don't do one set, three reps.",
                       "I already did one set, three reps.", "Just one sec.", "Maybe one set, three reps.", "Nine sets of three."):
            with self.subTest(speech=speech):
                state = self.auto_reply(transcript=speech)
                self.assertFalse(state["started"])
                self.assertIsNone(state["plan"])
                self.assertEqual(state["cue"]["purpose"], "clarify")

    def test_unframed_readiness_revokes_an_armed_automatic_reply(self):
        self.enable_mic()
        offer = self.play("offer")
        self.reply(offer, "Yes.", {"kind": "confirm"})
        self.play("readback")
        self.frames()
        ready = self.play("ready")
        turn = self.voice.arm_reply(ready, automatic=True)["reply_turn"]
        self.now += .8
        with self.assertRaisesRegex(ValueError, "No fresh listening window"):
            self.voice.capture(ready, b"\x01\x00" * 64, turn)
        self.assertFalse(self.voice.state()["started"])

    def ready_after_plan(self):
        self.enable_mic()
        offer = self.play("offer")
        plan = self.reply(offer, "One set of three.", {"kind": "propose", "sets": 1, "reps": 3})
        self.assertEqual(plan["plan"], (1, 3))
        self.play("readback")
        self.frames()
        return self.play("ready")

    def test_affirmative_readiness_phrases_do_not_depend_on_intent_model(self):
        def unavailable(*_):
            raise AssertionError("Readiness should not call intent inference")

        for phrase in ("Yes.", "Continue.", "Let's go!", "Come on, let's go.", "Move on.",
                       "Yes, continue. Come on, let's go. Move on.", "Yes, I’m ready."):
            with self.subTest(phrase=phrase):
                self.setUp()
                ready = self.ready_after_plan()
                self.voice.ingest.interpret = unavailable
                started = self.reply(ready, phrase, {"kind": "clarify"})
                self.assertTrue(started["started"])
                self.assertEqual(started["plan"], (1, 3))

    def test_readback_waits_for_framing_before_asking_readiness(self):
        self.enable_mic()
        self.reply(self.play("offer"), "One set of three.", {"kind": "propose", "sets": 1, "reps": 3})
        self.frames(cropped=True)
        self.assertIsNone(self.play("readback"))
        self.assertIsNone(self.voice.state()["cue"])
        self.assertTrue(self.pi.status()["workout"]["readiness_waits_for_view"])
        self.frames()
        self.assertIsNotNone(self.play("ready"))

    def test_negation_and_echo_never_start_on_affirmative_substrings(self):
        for phrase in ("Yes, but don't start.", "No, let's go later.", "Are you ready?", "Go ahead and get water."):
            with self.subTest(phrase=phrase):
                self.setUp()
                ready = self.ready_after_plan()
                self.assertFalse(self.reply(ready, phrase, {"kind": "ready"})["started"])
                self.assertEqual(self.voice.state()["plan"], (1, 3))

    def test_unclear_readiness_reasks_once_then_leaves_manual_continue(self):
        ready = self.ready_after_plan()
        self.assertFalse(self.reply(ready, "I said something else.", {"kind": "ready"})["started"])
        self.frames()
        second = self.play("ready")
        self.assertNotEqual(ready, second)
        self.assertFalse(self.reply(second, "I said something else.", {"kind": "ready"})["started"])
        self.frames()
        self.assertIsNone(self.voice.state()["cue"])
        self.assertIn("Continue without voice", self.pi.status()["workout"]["message"])
