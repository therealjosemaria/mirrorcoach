import importlib.util
import unittest
from pathlib import Path


spec = importlib.util.spec_from_file_location("sampling_compare", Path(__file__).with_name("compare.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SamplingCheck(unittest.TestCase):
    def test_velocity_boundary_is_explicit(self):
        self.assertEqual(module.state(-10.001), "lowering")
        self.assertEqual(module.state(-10), "hold")
        self.assertEqual(module.state(10), "hold")
        self.assertEqual(module.state(10.001), "rising")

    def test_repeated_analysis_is_identical_and_reads_no_new_pose(self):
        first, second = module.analyse(), module.analyse()
        self.assertEqual(first, second)
        self.assertEqual(first["new_pose_calls"], 0)

    def test_frame_times_are_decoded_source_times(self):
        for cadence in module.analyse()["comparisons"]:
            for sample in cadence["samples"]:
                self.assertEqual(sample["actual_seconds"], sample["frame_index"] / 25)
                self.assertLessEqual(abs(sample["actual_seconds"] - sample["requested_seconds"]), .020000001)
                self.assertLessEqual(sample["cached_state_time"], sample["actual_seconds"] + 1e-9)

    def test_short_pause_missing_at_one_fps_but_exposed_at_two_and_four(self):
        results = module.analyse()["comparisons"]
        self.assertEqual([c["frames"] for c in results], [4, 7, 13])
        self.assertEqual([c["missed_episodes"] for c in results], [1, 0, 0])
        self.assertTrue(results[0]["cached_episode_exposure"][2]["missed"])
        self.assertEqual(results[2]["cached_episode_exposure"][2]["delay_seconds"], .04)

    def test_image_exposure_is_not_sparse_motion_estimation(self):
        low = module.analyse()["comparisons"][0]
        last = low["samples"][-1]
        self.assertEqual(last["cached_state"], "hold")
        self.assertEqual(last["sparse_interval_state"], "rising")


if __name__ == "__main__":
    unittest.main()
