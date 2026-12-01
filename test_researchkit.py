import math
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

from researchkit import elbow_angle, paired_response, summarize_angles, read_csv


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


class CsvTests(unittest.TestCase):
    def test_reordered_headers_and_bom(self):
        rows = read_csv(io.StringIO("\ufeffangle_deg,time_s\n180,0\n90,1\n"), "angles")
        self.assertEqual(rows[1], {"angle_deg": 90.0, "time_s": 1.0})

    def test_bad_headers(self):
        for text in ("", "time_s,time_s\n0,1\n1,2", "time_s,angle_deg,private\n0,1,x"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "header"):
                read_csv(io.StringIO(text), "angles")

    def test_row_errors_do_not_echo_input(self):
        cases = [
            ("0,180\n1,PRIVATE_VALUE", "line 3: angle_deg must be numeric"),
            ("0,180\n1,nan", "line 3: angle_deg must be finite"),
            ("0,180\n0,90", "line 3: time_s must strictly increase"),
            ("0,180\n1,181", "line 3: angle_deg must be between"),
            ("0,180\n1,", "line 3: missing angle_deg"),
            ("0,180\n1,90,PRIVATE_VALUE", "line 3: incorrect number"),
            ("0,180\n\n1,90", "line 3: incorrect number"),
        ]
        for body, message in cases:
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, message) as caught:
                read_csv(io.StringIO("time_s,angle_deg\n" + body), "angles")
            self.assertNotIn("PRIVATE_VALUE", str(caught.exception))

    def test_incomplete_data(self):
        for body in ("", "0,180\n"):
            with self.assertRaisesRegex(ValueError, "at least two"):
                read_csv(io.StringIO("time_s,angle_deg\n" + body), "angles")

    def test_duplicate_ids_and_positive_baselines(self):
        header = "subject_id,a_baseline,a_post,b_baseline,b_post\n"
        for body, error in (("a,1,2,1,2\na,1,2,1,2", "duplicate subject_id"),
                            ("a,0,2,1,2\nb,1,2,1,2", "a_baseline must be positive")):
            with self.assertRaisesRegex(ValueError, error):
                read_csv(io.StringIO(header + body), "responses")

    def test_malformed_quotes(self):
        with self.assertRaisesRegex(ValueError, "malformed CSV"):
            read_csv(io.StringIO('time_s,angle_deg\n0,180\n1,"90'), "angles")

    def test_invalid_command(self):
        with self.assertRaisesRegex(ValueError, "Unknown CSV schema"):
            read_csv(io.StringIO(""), "unknown")

    def test_cli_success_and_private_error(self):
        script = Path(__file__).with_name("researchkit.py")
        example = script.with_name("synthetic_angles.csv")
        result = subprocess.run([sys.executable, str(script), "angles", str(example)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["observed_angle_range_deg"], 120)
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "input.csv"
            bad.write_text("time_s,angle_deg\n0,180\n1,PRIVATE_VALUE\n")
            result = subprocess.run([sys.executable, str(script), "angles", str(bad)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertIn("line 3: angle_deg must be numeric", result.stderr)
            self.assertNotIn("PRIVATE_VALUE", result.stderr)


if __name__ == "__main__":
    unittest.main()
