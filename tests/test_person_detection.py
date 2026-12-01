import unittest
from types import SimpleNamespace
import numpy as np
from mirrorcoach.person_detection import FocusedPoseDetector, focus_bounds


class FakeImage:
    def __init__(self, *, image_format=None, data):
        self.data = data
    def numpy_view(self):
        return self.data


class FakeDetector:
    def __init__(self, output):
        self.output = output
        self.calls = []
        self.closed = False
    def detect(self, image):
        self.calls.append(image.data.shape)
        return self.output
    def close(self):
        self.closed = True


class FocusedDetectorTest(unittest.TestCase):
    def setUp(self):
        point = SimpleNamespace(x=.5, y=.25, z=.3, visibility=.9)
        self.local_world = object()
        self.single = FakeDetector(SimpleNamespace(pose_landmarks=[[point]], pose_world_landmarks=[self.local_world]))
        self.multi_result = SimpleNamespace(pose_landmarks=[], pose_world_landmarks=[])
        self.multi = FakeDetector(self.multi_result)
        self.mp = SimpleNamespace(Image=FakeImage, ImageFormat=SimpleNamespace(SRGB=1))
        self.focus = FocusedPoseDetector(self.multi, self.single, self.mp, np)
        self.image = FakeImage(data=np.zeros((100,100,3), dtype=np.uint8))

    def test_full_frame_then_crop_returns_original_coordinates_and_aligned_world(self):
        self.assertIs(self.focus.detect(self.image), self.multi_result)
        self.focus.bounds = (.2, .1, .8, .9)
        self.focus.focused = True
        result = self.focus.detect(self.image)
        p = result.pose_landmarks[0][0]
        self.assertAlmostEqual(p.x, .5)
        self.assertAlmostEqual(p.y, .3)
        self.assertEqual(p.z, .3)
        self.assertIs(result.pose_world_landmarks[0], self.local_world)
        self.assertEqual(self.single.calls, [(80, 60, 3)])

    def test_tracking_loss_scans_full_frame_and_reset_discards_crop(self):
        self.focus.bounds = (.2, .1, .8, .9)
        self.focus.focused = True
        self.focus.note_selection(None)
        self.focus.detect(self.image)
        self.assertEqual(len(self.single.calls), 1)
        self.focus.note_selection(None)
        self.focus.detect(self.image)
        self.assertEqual(len(self.multi.calls), 1)
        self.focus.reset()
        self.focus.detect(self.image)
        self.assertEqual(len(self.multi.calls), 2)
        self.focus.close()
        self.assertTrue(self.multi.closed and self.single.closed)

    def test_single_person_uses_full_frame_after_selection(self):
        one = SimpleNamespace(pose_landmarks=[[object()]], pose_world_landmarks=[[object()]])
        self.multi.output = one
        self.assertIs(self.focus.detect(self.image), one)
        self.focus.note_selection([(.5, .5, 0., .9)] * 8)
        result = self.focus.detect(self.image)
        self.assertIs(result, self.single.output)
        self.assertEqual(self.single.calls, [(100, 100, 3)])

    def test_two_people_enable_focused_detection_after_selection(self):
        self.multi.output = SimpleNamespace(pose_landmarks=[[object()], [object()]], pose_world_landmarks=[])
        self.focus.detect(self.image)
        self.focus.note_selection([(.35, .3, 0., .9)] * 4 + [(.65, .7, 0., .9)] * 4)
        self.focus.detect(self.image)
        self.assertLess(self.single.calls[-1][0], 100)
        self.assertLess(self.single.calls[-1][1], 100)

    def test_box_requires_sufficient_visible_points_and_has_padding(self):
        self.assertIsNone(focus_bounds([(0.5,.5,0.,.9)]*7))
        box = focus_bounds([(.4,.3,0.,.9)]*4 + [(.6,.7,0.,.9)]*4)
        self.assertLess(box[0], .4)
        self.assertLess(box[1], .3)
        self.assertGreater(box[2], .6)
        self.assertGreater(box[3], .7)

if __name__ == '__main__':
    unittest.main()
