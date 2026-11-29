"""Only a confirmed crop may interrupt workout audio, and reps are first."""
from unittest import TestCase
from unittest.mock import Mock
from uuid import uuid4

from browser_voice import VoiceLane
from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_pose import confirmed_crop
from mirrorcoach.pi_squat_service import SquatDevelopment
from mirrorcoach.pi_squat_session import Observation
from phone_workout import LocalWorkout


CROP = "You're out of frame. Please step back into view."


class FramingExercise:
    def __init__(self):
        self.now = 0.
        self.seq = 0
        self.pi = LocalWorkout(SquatDevelopment(pose=Mock(side_effect=lambda _: self.observation),
                                                clock=lambda: self.now, split_voice=True))
        self.generated = []
        self.lane = self.pi.voice = VoiceLane(self.pi, None, None, self.synth)
        self.pi.call("preview", "relay", generation=str(uuid4()))
        self.pi.call("squatting", "control")
        self.frames("clear", 8)
        self.pi.call("control/begin", "control", sets=4, reps=6, revision=1)
        self.lane.enable()

    def synth(self, text):
        self.generated.append(text)
        return b"audio", 0.

    def frames(self, issue, count, angle=179):
        quality = {part: check("green", "visible") for part in FRAME_CHECKS}
        if issue in {"body", "center", "landmarks", "light", "blur"}:
            quality[issue] = check("red", "Unqualified image")
        if issue == "crop":
            quality["body"] = check("red", "Framing cut off the feet")
        self.observation = Observation(angle, issue == "clear", quality=quality, confirmed_crop=issue == "crop")
        for _ in range(count):
            self.now += .1
            self.seq += 1
            self.pi.call("frame", "relay", seconds=self.now, sequence=self.seq, jpeg="AA==")
        return self.lane.state()

    def queue(self, kind, text):
        status = self.pi.status()
        event = self.pi.app.session.event(kind, text)
        self.lane.observe_events({**status, "events": [event]})


class FramingPlaybackTest(TestCase):
    def test_near_edge_center_occlusion_and_feed_loss_are_silent(self):
        work = FramingExercise()
        for issue in ("body", "center", "landmarks", "light", "blur"):
            with self.subTest(issue=issue):
                self.assertIsNone(work.frames(issue, 12)["cue"])
                self.assertIsNone(work.frames("clear", 12)["cue"])
        work.now += .6
        work.pi.call("tick", "relay")
        self.assertIsNone(work.lane.state()["cue"])

    def test_crop_requires_three_frames_and_speaks_once_until_recovery(self):
        work = FramingExercise()
        self.assertIsNone(work.frames("crop", 2)["cue"])
        cue = work.frames("crop", 1)["cue"]
        self.assertEqual(cue["text"], CROP)
        self.assertEqual(cue["framing"]["condition"], "crop")
        self.assertEqual(work.lane.fetch_cue(cue["cue_id"]), b"audio")
        work.lane.ended(cue["cue_id"])
        self.assertIsNone(work.frames("crop", 100)["cue"])
        self.assertIsNone(work.frames("clear", 20)["cue"])
        self.assertEqual(work.frames("crop", 3)["cue"]["text"], CROP)

    def test_restored_frame_revokes_queued_and_fetched_warning(self):
        for fetch_before_recovery in (False, True):
            with self.subTest(fetch_before_recovery=fetch_before_recovery):
                work = FramingExercise()
                cue = work.frames("crop", 4)["cue"]
                if fetch_before_recovery:
                    work.lane.fetch_cue(cue["cue_id"])
                    self.assertEqual(work.lane.state()["framing_playback"], cue["cue_id"])
                self.assertIsNone(work.frames("clear", 8)["cue"])
                self.assertIsNone(work.lane.state()["framing_playback"])
                with self.assertRaises(ValueError):
                    work.lane.fetch_cue(cue["cue_id"])

    def test_warning_recovered_during_synthesis_cannot_play(self):
        work = FramingExercise()
        crop = work.frames("crop", 4)["cue"]

        def changing_synth(text):
            work.frames("clear", 8)
            return work.synth(text)

        work.lane.synth = changing_synth
        with self.assertRaisesRegex(ValueError, "changed before playback"):
            work.lane.fetch_cue(crop["cue_id"])
        self.assertIsNone(work.lane.played)
        self.assertIsNone(work.lane.state()["cue"])

    def test_completed_rep_preempts_queued_feedback_and_plays_first(self):
        work = FramingExercise()
        work.lane.spoken_count = True
        work.frames("clear", 8)
        work.frames("clear", 17, angle=69)
        work.queue("affirmation", "Good stance.")
        result = work.frames("clear", 15)
        self.assertEqual(work.pi.status()["current_reps"], 1)
        self.assertEqual(result["cue"]["text"], "1")
        count = result["cue"]["cue_id"]
        work.lane.fetch_cue(count)
        work.lane.ended(count)
        self.assertEqual(work.lane.state()["cue"]["text"], "Good stance.")

    def test_count_revokes_current_warning_playback_and_survives_queue_pressure(self):
        work = FramingExercise()
        work.lane.spoken_count = True
        crop = work.frames("crop", 4)["cue"]
        work.lane.fetch_cue(crop["cue_id"])
        work.queue("count", "1")
        for _ in range(8):
            work.queue("rest", "Take a break.")
        self.assertIsNone(work.lane.state()["framing_playback"])
        work.lane.cancel(crop["cue_id"])
        self.assertEqual(work.lane.state()["cue"]["text"], "1")

    def test_border_geometry_needs_a_confident_point_past_the_image(self):
        points = [(.5, .5, 0., .9)] * 33
        bounds = (0., 0., 1., 1.)
        for position, confidence, expected in ((.989, .95, False), (1.02, .25, False), (1.02, .91, True)):
            with self.subTest(position=position, confidence=confidence):
                points[31] = (.5, position, 0., confidence)
                self.assertEqual(confirmed_crop(points, bounds), expected)
        self.assertFalse(confirmed_crop(None, bounds))
