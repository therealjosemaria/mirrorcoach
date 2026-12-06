import unittest
from mirrorcoach.pi_squat_guided import FRAME_CHECKS, ReadinessChecks, check
from mirrorcoach.pi_squat_pose import REQUIRED, all_count_landmarks_inside, pose_checks

class ReplayNearEdge(unittest.TestCase):
    def setUp(self):
        self.points = [(0.5,0.5,0.0,0.9)] * 33
        self.points[31] = (0.5,0.98,0.0,0.9)
        self.checks = ReadinessChecks()
        self.quality = {key: check("green","OK") for key in FRAME_CHECKS}

    def test_visible_border_is_a_warning_not_missing_landmarks(self):
        self.assertTrue(all_count_landmarks_inside(self.points))
        body = pose_checks(self.points, direct_view=True)["body"]
        self.assertEqual(body["state"], "red")
        self.quality["body"] = body
        self.checks.update_frame(self.quality)
        self.assertFalse(self.checks.motion_allowed())  # live and setup stay strict
        self.assertTrue(self.checks.motion_allowed(replay_clear_landmarks_near_edge=True))
        self.assertEqual(self.checks.latest["body"]["state"], "red")

    def test_cropped_low_confidence_or_absent_are_not_border_only(self):
        for i in (*REQUIRED,29,30):
            for value in [(0.5,0.996,0.0,0.9), (0.5,0.98,0.0,0.5)]:
                if i in (29,30) and value[3] < .6:
                    continue
                with self.subTest(i=i,value=value):
                    points=self.points.copy()
                    points[i]=value
                    self.assertFalse(all_count_landmarks_inside(points))
        self.assertFalse(all_count_landmarks_inside(None))

    def test_heel_behind_the_shoe_needs_an_in_frame_position_not_visibility(self):
        # Facing the camera a heel is hidden by its own shoe; its visibility
        # score drops while its position stays inside the frame.
        for i in (29,30):
            with self.subTest(i=i):
                points=self.points.copy()
                points[i]=(0.5,0.9,0.0,0.3)
                self.assertTrue(all_count_landmarks_inside(points))
                points[31]=(0.5,0.9,0.0,0.9)
                self.assertEqual(pose_checks(points, direct_view=True)["body"]["state"], "green")
                points[i]=(0.5,0.985,0.0,0.3)
                self.assertEqual(pose_checks(points, direct_view=True)["body"]["state"], "red")

    def test_other_quality_cannot_be_bypassed(self):
        for gate in set(FRAME_CHECKS) - {"body"}:
            for state in ("red","unknown"):
                with self.subTest(gate=gate,state=state):
                    self.checks.update_frame({**self.quality,"body":check("red","Framing"),gate:check(state,"Failed")})
                    self.assertFalse(self.checks.motion_allowed(replay_clear_landmarks_near_edge=True))

if __name__=="__main__":
    unittest.main()
