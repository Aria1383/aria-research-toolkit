import math
import unittest

from researchkit import elbow_angle, paired_response, summarize_angles


class AngleTests(unittest.TestCase):
    def test_known_geometry(self):
        self.assertAlmostEqual(elbow_angle((-1, 0), (0, 0), (1, 0)), 180)
        self.assertAlmostEqual(elbow_angle((1, 0), (0, 0), (0, 1)), 90)
        self.assertAlmostEqual(elbow_angle((0, 0, 1), (0, 0, 0), (0, 1, 0)), 90)

    def test_translation_and_scale_invariance(self):
        self.assertAlmostEqual(elbow_angle((12, 10), (10, 10), (10, 12)), 90)

    def test_invalid_geometry(self):
        for points in [((0, 0), (0, 0), (1, 0)),
                       ((1, 0), (0, 0, 0), (0, 1)),
                       ((math.nan, 0), (0, 0), (0, 1))]:
            with self.assertRaises(ValueError):
                elbow_angle(*points)

    def test_irregular_sampling_and_distinct_velocity_endpoints(self):
        result = summarize_angles([0, 0.5, 2], [180, 90, 180])
        self.assertEqual(result["observed_angle_range_deg"], 90)
        self.assertEqual(result["peak_absolute_velocity_deg_s"], 180)
        self.assertEqual(result["signed_velocity_range_deg_s"], 240)

    def test_stationary_signal(self):
        result = summarize_angles([0, 1, 2], [90, 90, 90])
        self.assertEqual(result["peak_absolute_velocity_deg_s"], 0)

    def test_invalid_times_and_angles(self):
        for times, angles in [([0, 0], [90, 90]), ([1, 0], [90, 90]),
                              ([0, 1], [90]), ([0], [90]),
                              ([0, 1], [90, math.inf]), ([0, 1], [0, 181])]:
            with self.assertRaises(ValueError):
                summarize_angles(times, angles)


class ResponseTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(subject_id="one", a_baseline=10, a_post=14,
                          b_baseline=10, b_post=15),
                     dict(subject_id="two", a_baseline=20, a_post=28,
                          b_baseline=20, b_post=26)]

    def test_hand_calculated_pairs(self):
        result = paired_response(self.rows)
        self.assertEqual(result["n_pairs"], 2)
        self.assertEqual(result["mean_difference_b_minus_a"], -0.5)
        self.assertAlmostEqual(result["sd_difference"], math.sqrt(4.5))
        self.assertEqual(result["mean_a_percent_change"], 40)
        self.assertEqual(result["mean_b_percent_change"], 40)

    def test_order_invariance(self):
        self.assertEqual(paired_response(self.rows), paired_response(self.rows[::-1]))

    def test_duplicate_and_empty_ids(self):
        for identity in ("one", " "):
            self.rows[1]["subject_id"] = identity
            with self.assertRaises(ValueError):
                paired_response(self.rows)

    def test_invalid_baseline(self):
        for baseline in (0, -1, math.nan, math.inf):
            self.rows[0]["a_baseline"] = baseline
            with self.assertRaises(ValueError):
                paired_response(self.rows)

    def test_insufficient_pairs(self):
        with self.assertRaises(ValueError):
            paired_response(self.rows[:1])


if __name__ == "__main__":
    unittest.main()
