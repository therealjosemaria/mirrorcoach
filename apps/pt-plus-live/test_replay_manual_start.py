"""Owner replay confirmation uses the submitted plan and fresh pose evidence."""

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_pose import ANGLE_SETUP
from mirrorcoach.pi_squat_session import Observation
from replay_workout import REPLAY_OPENING, ReplayLane


class PreparedFrames:
    def reset(self):
        self.clear = False
        self.calibrating = False

    def __call__(self, jpeg):
        quality = {name: check("green", "Visible") for name in FRAME_CHECKS}
        if not self.clear:
            quality["body"] = check("red", "Feet outside view")
        if self.calibrating:
            quality["landmarks"] = check("unknown", ANGLE_SETUP)
        return Observation(None if self.calibrating else 179, self.clear, quality=quality)


class ReplayStartTest(TestCase):
    def setUp(self):
        self.time = 0.
        self.sequence = 0
        now = patch("replay_workout.monotonic", lambda: self.time)
        now.start()
        self.addCleanup(now.stop)
        self.worker = SimpleNamespace(transcribe=None, interpret=None, synthesize=None)

    def open(self, *, full=True, fixture=False, reps=3, sets=1):
        self.lane = ReplayLane(None, "fixture.invalid", "fixture", self.worker, fixture_voice=fixture)
        self.lane.model = PreparedFrames()
        return self.lane.open(reps, full, sets=sets)

    def frames(self, clear, n):
        self.lane.model.clear = clear
        for _ in range(n):
            self.sequence += 1
            self.time += 1/12
            self.lane.last_frame = self.time
            value = self.lane.pi.call("frame", "relay", sequence=self.sequence, seconds=self.time, jpeg="AA==")
            result = self.lane.progress({"sequence": value["sequence"], "events": value["events"]})
        return result

    def test_full_replay_uses_start_tap_and_exact_visible_plan(self):
        self.assertFalse(self.open()["dialogue"])
        blocked = self.frames(False, 15)
        self.assertTrue(blocked["start_requested"])
        self.assertEqual(blocked["workout"]["saved"], (1, 3))
        self.assertEqual(blocked["workout"]["stage"], "waiting_readiness")
        self.assertEqual(blocked["workout"]["elapsed"], 0)
        self.assertEqual(blocked["total_reps"], 0)
        clear = self.frames(True, 8)
        self.assertEqual(clear["workout"]["stage"], "active")
        self.assertFalse(clear["start_requested"])
        state = self.lane.voice.enable()
        self.assertIsNone(state["prompt"])
        self.assertIsNone(state["cue"])

    def test_continue_without_voice_is_live_even_before_ready(self):
        self.assertTrue(self.open(fixture=True)["dialogue"])
        early = self.frames(False, 8)
        self.assertFalse(early["start_requested"])
        self.lane.request_start(2, 5, early["workout"]["revision"])
        self.assertEqual(self.lane.summary()["workout"]["saved"], (2, 5))
        self.assertTrue(self.lane.summary()["start_requested"])
        self.assertFalse(self.lane.dialogue)
        self.assertEqual(self.frames(True, 8)["workout"]["stage"], "active")

    def test_fixture_conversation_does_not_autostart(self):
        self.assertTrue(self.open(fixture=True)["dialogue"])
        self.assertEqual(self.frames(True, 10)["workout"]["stage"], "waiting_plan")

    def test_count_only_keeps_one_set_and_starts_from_frames(self):
        self.open(full=False, reps=7, sets=5)
        self.assertEqual(self.frames(False, 5)["workout"]["saved"], (1, 7))
        self.assertEqual(self.frames(True, 8)["workout"]["stage"], "active")

    def test_visible_but_uncalibrated_has_distinct_status_and_playback_only(self):
        self.open()
        self.lane.model.calibrating = True
        result = self.frames(True, 8)
        self.assertEqual(result["workout"]["counting_status"],
                         "Person detected. Checking the standing angle before counting.")
        self.assertEqual(result["workout"]["stage"], "waiting_readiness")
        self.assertEqual(result["total_reps"], 0)
        speech = self.lane.enable_audio(True)
        self.assertEqual(speech["cue"]["text"], REPLAY_OPENING)
        self.assertIsNone(speech["prompt"])
        self.assertIsNone(self.lane.pi.status()["workout"]["voice_epoch"])
        self.assertFalse(speech["can_request_reply"])
        self.assertEqual(self.lane.enable_audio(True)["cue"], speech["cue"])
        self.lane.model.calibrating = False
        self.assertEqual(self.frames(True, 8)["workout"]["stage"], "active")
        self.assertEqual(self.lane.voice.state()["cue"], speech["cue"])

    def test_cropped_body_still_blocks_start_but_can_play_opening(self):
        self.open()
        result = self.frames(False, 8)
        self.assertEqual(result["workout"]["counting_status"], "Feet outside view")
        self.assertFalse(result["workout"]["can_begin"])
        self.assertEqual(result["total_reps"], 0)
        self.assertEqual(self.lane.enable_audio(False)["cue"]["text"], REPLAY_OPENING)
        self.assertFalse(self.lane.voice.spoken_count)
