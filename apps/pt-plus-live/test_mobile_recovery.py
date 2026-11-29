"""Manual start and finish use real workout dispatch without a voice connection."""

import unittest
from uuid import uuid4

from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_service import SquatDevelopment


class ManualControls(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.sequence = 0
        self.generation = str(uuid4())
        self.app = SquatDevelopment(clock=lambda: self.now, split_voice=True)
        self.dispatch("preview")
        self.dispatch("squatting")

    def dispatch(self, path, **body):
        return self.app.dispatch("/v1/" + path, {"generation": self.generation, **body})

    def frames(self, count=4):
        for _ in range(count):
            self.now += 1/12
            self.sequence += 1
            quality = {part: check("green", "Synthetic otherwise-clear frame.") for part in FRAME_CHECKS}
            self.dispatch("frame", sequence=self.sequence, seconds=self.now, angle=179, framed=True, quality=quality)

    def test_begin_commits_defaults_without_speaker_mic_or_prior_save(self):
        self.frames()
        state = self.app.status()["workout"]
        self.assertEqual(state["stage"], "waiting_plan")
        self.assertIsNone(state["accepted_plan"])
        self.assertTrue(state["can_begin"])
        state = self.dispatch("control/begin", sets=4, reps=6, revision=state["revision"])["workout"]
        self.assertEqual(state["stage"], "active")
        self.assertEqual(state["accepted_plan"], (4, 6))
        self.assertIsNone(state["prompt_id"])

    def test_begin_uses_the_exact_edited_fields(self):
        self.frames()
        self.dispatch("control/save-plan", sets=4, reps=6, revision=1)
        result = self.dispatch("control/begin", sets=2, reps=5, revision=2)
        self.assertEqual(result["workout"]["accepted_plan"], (2, 5))
        self.assertEqual(result["workout"]["revision"], 3)

    def test_begin_guard_preserves_missing_plan_and_rejects_bad_fields(self):
        with self.assertRaises(ValueError):
            self.dispatch("control/begin", sets=2, reps=5, revision=1)
        self.frames()
        for fields in ((2, 5, 0), (9, 5, 1), (2, 0, 1)):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.dispatch("control/begin", sets=fields[0], reps=fields[1], revision=fields[2])
        self.assertIsNone(self.app.status()["workout"]["accepted_plan"])

    def test_reservation_preserves_initial_deadline_and_is_once_only(self):
        from mirrorcoach.pi_squat_guided import check
        self.dispatch("phone-checks", checks={"audio": check("green", "Test speaker")})
        epoch = str(uuid4())
        event = self.dispatch("voice-connection", voice_epoch=epoch)["workout"]["pending_playback"]
        self.dispatch("voice-played", voice_epoch=epoch, cue_id=event["cue_id"], revision=1, played=True)
        prompt = self.app.status()["workout"]["prompt_id"]
        self.now += 4.9
        self.dispatch("voice-reserve", voice_epoch=epoch, prompt_id=prompt)
        with self.assertRaises(ValueError):
            self.dispatch("voice-reserve", voice_epoch=epoch, prompt_id=prompt)
        self.now += 5.1
        self.assertEqual(self.app.status()["workout"]["prompt_id"], prompt)
        self.now += 3.1
        self.assertIsNone(self.app.status()["workout"]["prompt_id"])

    def test_visible_start_waits_for_fresh_framing_then_starts_once(self):
        armed = self.dispatch("control/begin", sets=2, reps=5, revision=1, when_framed=True)
        self.assertTrue(armed["workout"]["manual_start_pending"])
        self.assertEqual(armed["workout"]["accepted_plan"], (2, 5))
        self.assertFalse(armed["started"])
        self.assertEqual(armed["current_reps"], 0)
        self.assertIsNone(armed["workout"]["pending_playback"])
        with self.assertRaises(ValueError):
            self.dispatch("control/begin", sets=2, reps=5, revision=2, when_framed=True)
        self.frames(count=2)
        self.assertFalse(self.app.status()["started"])
        self.frames(count=4)
        active = self.app.status()
        self.assertTrue(active["started"])
        self.assertFalse(active["workout"]["manual_start_pending"])
        self.assertEqual(active["current_reps"], 0)

    def test_expiry_rejects_later_framing_without_another_tap(self):
        self.dispatch("control/begin", sets=2, reps=5, revision=1, when_framed=True)
        self.now += 46
        self.frames(count=8)
        state = self.app.status()
        self.assertFalse(state["started"])
        self.assertTrue(state["workout"]["vision_ready"])
        self.assertFalse(state["workout"]["manual_start_pending"])

    def test_cancel_setup_revokes_queued_start(self):
        self.dispatch("control/begin", sets=2, reps=5, revision=1, when_framed=True)
        self.dispatch("control/finish", revision=2)
        self.frames(count=8)
        state = self.app.status()
        self.assertFalse(state["started"])
        self.assertEqual(state["workout"]["stage"], "refused")
        self.assertFalse(state["workout"]["manual_start_pending"])

    def test_camera_replacement_revokes_queued_start(self):
        self.dispatch("control/begin", sets=2, reps=5, revision=1, when_framed=True)
        self.generation = str(uuid4())
        self.dispatch("preview")
        self.frames(count=8)
        self.assertFalse(self.app.status()["started"])
        self.assertFalse(self.app.status()["workout"]["manual_start_pending"])

    def test_finish_after_camera_frames_expire(self):
        self.frames()
        result = self.dispatch("control/begin", sets=4, reps=6, revision=1)
        self.now += 10
        self.assertFalse(self.app.status()["workout"]["vision_ready"])
        ended = self.dispatch("control/finish", revision=result["workout"]["revision"])
        self.assertEqual(ended["workout"]["stage"], "stopped")
        with self.assertRaises(ValueError):
            self.dispatch("control/finish", revision=result["workout"]["revision"])


if __name__ == "__main__":
    unittest.main()
