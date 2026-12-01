import base64
from io import BytesIO
from types import SimpleNamespace
import unittest
from uuid import uuid4

import numpy as np
from PIL import Image

from mirrorcoach.person_selection import CoveragePersonSelector
from mirrorcoach.pi_squat_guided import FRAME_CHECKS
from mirrorcoach.pi_squat_pose import PiSquatPose
from mirrorcoach.pi_squat_service import SquatDevelopment
from mirrorcoach.pi_squat_session import Observation
from tests.test_person_selection import pose


def landmarks(points, marker):
    return [SimpleNamespace(x=p[0], y=p[1], z=marker, visibility=p[3]) for p in points]


def result(people):
    return SimpleNamespace(pose_landmarks=[landmarks(p, marker) for p, marker in people],
                           pose_world_landmarks=[landmarks(p, marker + 10) for p, marker in people])


class SelectionDetector:
    def note_selection(self, points):
        pass

    def reset(self):
        pass


class LivePersonPosePathTest(unittest.TestCase):
    def test_selected_image_and_world_points_follow_person_when_order_flips(self):
        adapter = PiSquatPose.__new__(PiSquatPose)
        adapter.person_selector = CoveragePersonSelector()
        adapter.detector = SelectionDetector()
        adapter.replay_near_edge = False
        person, other = pose(.7), pose(.2, missing=(25, 26, 27, 28))
        for _ in range(2):
            self.assertTrue(adapter._select_pose(result([(other, 1), (person, 2)]))[2])
        image, world, uncertain = adapter._select_pose(result([(other, 1), (person, 2)]))
        self.assertFalse(uncertain)
        self.assertEqual((image[0][2], world[0][2]), (2, 12))
        image, world, uncertain = adapter._select_pose(result([(person, 2), (other, 1)]))
        self.assertFalse(uncertain)
        self.assertEqual((image[0][2], world[0][2]), (2, 12))
        # Internal pose reset must not let a lone bystander take over.
        adapter.reset(keep_person=True)
        image, world, uncertain = adapter._select_pose(result([(other, 1)]))
        self.assertIsNone(image)
        self.assertIsNone(world)
        self.assertTrue(uncertain)
        # A new camera/workout reset can choose the currently best person.
        adapter.reset()
        for _ in range(2):
            self.assertTrue(adapter._select_pose(result([(other, 1)]))[2])
        image, world, uncertain = adapter._select_pose(result([(other, 1)]))
        self.assertFalse(uncertain)
        self.assertEqual((image[0][2], world[0][2]), (1, 11))

    def test_misaligned_world_detections_are_unknown_without_changing_lock(self):
        adapter = PiSquatPose.__new__(PiSquatPose)
        adapter.person_selector = CoveragePersonSelector()
        adapter.detector = SelectionDetector()
        selected, other = pose(.7), pose(.2)
        for _ in range(3): adapter._select_pose(result([(selected, 2)]))
        mismatched = result([(other, 1), (selected, 2)])
        mismatched.pose_world_landmarks.pop()
        self.assertEqual(adapter._select_pose(mismatched), (None, None, True))
        self.assertEqual(adapter._select_pose(result([(other, 1)])), (None, None, True))
        self.assertFalse(adapter._select_pose(result([(selected, 2)]))[2])

    def test_uncertain_person_marks_motion_as_discontinuous(self):
        adapter = PiSquatPose.__new__(PiSquatPose)
        adapter.person_selector = CoveragePersonSelector()
        for _ in range(3): adapter.person_selector.choose([pose(.7)])
        adapter.image, adapter.np = Image, np
        adapter.mp = SimpleNamespace(ImageFormat=SimpleNamespace(SRGB=1), Image=lambda **kw: kw)
        adapter.detector = SelectionDetector()
        adapter.detector.detect = lambda _: result([(pose(.2), 1)])
        adapter.replay_near_edge = adapter.phone_partial = adapter.browser_counting = False
        adapter.direct_view = True
        adapter.live_continuity = True
        adapter.observe_landmarks = lambda *args, **kwargs: Observation(None, False, replay_pose_continuity=True)
        buff = BytesIO()
        Image.new('RGB', (32, 32), 'white').save(buff, format='JPEG')
        observed = adapter(buff.getvalue(), coaching_sample=True)
        self.assertTrue(observed.person_uncertain)
        self.assertFalse(observed.replay_view_changed)
        self.assertFalse(observed.replay_pose_continuity)
        self.assertIsNone(observed.coaching_input[0])

    def test_service_holds_brief_missing_person_only_and_resets_after_long_gap(self):
        checks = {name: {'state': 'green', 'reason': 'visible'} for name in FRAME_CHECKS}
        class Pose:
            live_continuity = True
            browser_counting = True
            angle = 180.
            uncertain = False
            cut = False
            def reset(self): pass
            def __call__(self, image, **options):
                if self.uncertain:
                    return Observation(None, False, quality=checks, person_uncertain=True,
                                       replay_view_changed=self.cut)
                return Observation(self.angle, True, quality=checks, full_body_landmarks_inside=True)
        now, model = [1.], Pose()
        app = SquatDevelopment(model, clock=lambda: now[0], split_voice=True,
                               phone_tracking=True, manual_counting=True, continuous_counting=True)
        generation = str(uuid4())
        app.dispatch('/v1/preview', {'generation': generation})
        app.dispatch('/v1/control/begin', {'generation': generation, 'revision': app.status()['workout']['revision']})
        sequence = 0
        def frames(angle, n, uncertain=False):
            nonlocal sequence
            model.angle, model.uncertain = angle, uncertain
            for _ in range(n):
                now[0] += .1
                app.dispatch('/v1/frame', {'generation': generation, 'sequence': sequence,
                    'seconds': sequence * .1, 'jpeg': base64.b64encode(b'frame').decode()})
                sequence += 1
        frames(180., 8)
        frames(80., 10)
        self.assertTrue(app.session.lowered)
        frames(None, 2, uncertain=True)
        self.assertTrue(app.session.lowered)
        self.assertEqual(app.session.current, 0)
        # A unique match to the original track can complete the observed rep.
        frames(80., 2)
        frames(180., 12)
        self.assertEqual(app.session.current, 1)
        # A bystander/ambiguous detection stays uncertain for >250ms. A later
        # upright frame cannot complete that abandoned partial repetition.
        frames(80., 10)
        self.assertTrue(app.session.lowered)
        frames(None, 3, uncertain=True)
        self.assertFalse(app.session.lowered)
        frames(180., 12)
        self.assertEqual(app.session.current, 1)
        frames(80., 10)
        frames(180., 12)
        self.assertEqual(app.session.current, 2)
        frames(80., 10)
        self.assertTrue(app.session.lowered)
        model.cut = True
        frames(None, 1, uncertain=True)
        self.assertFalse(app.session.lowered)
        model.cut = False
        frames(180., 12)
        self.assertEqual(app.session.current, 2)


if __name__ == '__main__':
    unittest.main()
