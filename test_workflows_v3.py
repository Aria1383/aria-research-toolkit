"""Integration, numerical edge cases, and independently derived simulation tests."""

import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from researchkit import (angles_from_landmarks, read_csv, summarize_angles,
                         paired_response, write_new_outputs)
from noise_demo import benchmark_artifacts, benchmark_scenarios

ROOT = Path(__file__).resolve().parent


class LandmarkTests(unittest.TestCase):
    def test_normalized_coordinate_scaling(self):
        with (ROOT / "synthetic_landmarks.csv").open(newline="") as stream:
            rows = read_csv(stream, "landmarks")
        result = angles_from_landmarks(rows, 2, 1)
        for row, expected in zip(result, (180, 120, 60, 120, 180)):
            self.assertAlmostEqual(row["angle_deg"], expected, places=9)
        unscaled = angles_from_landmarks(rows)
        self.assertNotAlmostEqual(unscaled[1]["angle_deg"], 120, places=2)

    def test_invalid_scales(self):
        for x, y in ((0, 1), (-1, 1), (1, 0), (math.inf, 1), (1, math.nan)):
            with self.subTest(x=x, y=y), self.assertRaises(ValueError):
                angles_from_landmarks([], x, y)

    def test_invalid_geometry_does_not_leak_value(self):
        row = {"time_s": 0, "shoulder_x": "PRIVATE", "shoulder_y": 0,
               "elbow_x": 0, "elbow_y": 0, "wrist_x": 1, "wrist_y": 0}
        with self.assertRaisesRegex(ValueError, "data row 1") as caught:
            angles_from_landmarks([row, row])
        self.assertNotIn("PRIVATE", str(caught.exception))
        row["shoulder_x"] = 0
        with self.assertRaisesRegex(ValueError, "degenerate"):
            angles_from_landmarks([row, row])

    def test_recording_order_preserved_and_invalid_time_rejected(self):
        with (ROOT / "synthetic_landmarks.csv").open(newline="") as stream:
            rows = read_csv(stream, "landmarks")
        self.assertEqual([r["time_s"] for r in angles_from_landmarks(rows)],
                         [r["time_s"] for r in rows])
        with self.assertRaises(ValueError):
            angles_from_landmarks(rows[::-1])

    def test_landmark_cli_exports_equivalent_analysis(self):
        with tempfile.TemporaryDirectory() as tmp:
            angles, report = Path(tmp) / "angles.csv", Path(tmp) / "report.html"
            result = subprocess.run([sys.executable, str(ROOT / "researchkit.py"), "landmarks",
                                     str(ROOT / "synthetic_landmarks.csv"), "--scale-x", "2",
                                     "--angles-csv", str(angles), "--html-report", str(report), "--synthetic"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            derived = json.loads(result.stdout)
            reanalysis = subprocess.run([sys.executable, str(ROOT / "researchkit.py"), "angles", str(angles)],
                                        capture_output=True, text=True)
            self.assertEqual(reanalysis.returncode, 0, reanalysis.stderr)
            conversion = derived.pop("coordinate_conversion")
            self.assertEqual(conversion, {"source": "generic_2d_landmarks", "scale_x": 2.0, "scale_y": 1.0})
            self.assertEqual(derived, json.loads(reanalysis.stdout))
            self.assertAlmostEqual(derived["observed_angle_range_deg"], 120, places=9)
            self.assertTrue(report.exists())

    def test_angle_cli_rejects_landmark_options(self):
        result = subprocess.run([sys.executable, str(ROOT / "researchkit.py"), "angles",
                                 str(ROOT / "synthetic_angles.csv"), "--scale-x", "2"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("only to the landmarks command", result.stderr)
        self.assertEqual(result.stdout, "")


class OutputAndNumericalTests(unittest.TestCase):
    def test_existing_output_is_preserved_and_new_file_rolled_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            new, existing = Path(tmp) / "new.txt", Path(tmp) / "existing.txt"
            existing.write_text("original")
            with self.assertRaises(FileExistsError):
                write_new_outputs([(new, "new data"), (existing, "replacement")])
            self.assertFalse(new.exists())
            self.assertEqual(existing.read_text(encoding="utf-8"), "original")

    def test_write_failure_rolls_back_earlier_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            new, invalid = Path(tmp) / "new.txt", Path(tmp) / "missing" / "invalid.txt"
            with self.assertRaises(OSError):
                write_new_outputs([(new, "new data"), (invalid, "other")])
            self.assertFalse(new.exists())

    def test_duplicate_output_names_rejected_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "output.txt"
            with self.assertRaisesRegex(ValueError, "distinct"):
                write_new_outputs([(path, "one"), (path, "two")])
            self.assertFalse(path.exists())

    def test_successful_outputs_and_empty_output_set(self):
        write_new_outputs([])
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a", Path(tmp) / "b"
            write_new_outputs([(a, "one"), (b, "two")])
            self.assertEqual((a.read_text(encoding="utf-8"), b.read_text(encoding="utf-8")), ("one", "two"))

    def test_velocity_range_overflow_rejected(self):
        with self.assertRaisesRegex(ValueError, "velocity range overflow"):
            summarize_angles([0, 1e-306, 2e-306], [0, 100, 0])

    def test_percentage_calculation_avoids_spurious_overflow(self):
        rows = [dict(subject_id=str(i), a_baseline=1e308, a_post=1.5e308,
                     b_baseline=1e308, b_post=1.5e308) for i in range(2)]
        result = paired_response(rows)
        self.assertAlmostEqual(result["mean_a_percent_change"], 50)
        self.assertTrue(all(math.isfinite(v) for v in result.values()))


class NoiseBenchmarkTests(unittest.TestCase):
    def test_four_explicit_synthetic_scenarios(self):
        scenarios = benchmark_scenarios()
        self.assertEqual([s["scenario"] for s in scenarios],
                         ["regular_clean", "regular_noisy", "gap_clean", "gap_noisy"])
        self.assertEqual([s["samples"] for s in scenarios], [201, 201, 186, 186])
        self.assertEqual([s["intervals_above_0_2_s"] for s in scenarios], [0, 0, 1, 1])

    def test_clean_rate_matches_exact_sinusoidal_secant_formula(self):
        clean = benchmark_scenarios()[0]
        # For cos(pi*t), the centered secant is the midpoint derivative times
        # sinc(pi*dt/2). The ratio is an independent analytic check.
        factor = math.sin(math.pi * 0.05 / 2) / (math.pi * 0.05 / 2)
        for actual, reference in zip(clean["velocities"], clean["reference_derivative"]):
            self.assertAlmostEqual(actual, reference * factor, places=9)

    def test_rmse_matches_independent_computation(self):
        scenario = benchmark_scenarios()[0]
        # Fixed-interval sinusoidal sampling has an exact RMS midpoint derivative
        # of 50*pi/sqrt(2) over this integer number of periods.
        factor = math.sin(math.pi * 0.05 / 2) / (math.pi * 0.05 / 2)
        expected = (1 - factor) * 50 * math.pi / math.sqrt(2)
        self.assertAlmostEqual(scenario["midpoint_derivative_rmse_deg_s"], expected, places=9)

    def test_benchmark_artifacts_are_reproducible_and_finite(self):
        import xml.etree.ElementTree as ET
        artifacts = benchmark_artifacts()
        for name, content in artifacts.items():
            self.assertEqual((ROOT / name).read_text(encoding="utf-8"), content)
        ET.fromstring(artifacts["synthetic_noise_preview.svg"])
        payload = json.loads(artifacts["synthetic_noise_benchmark.json"])
        self.assertTrue(payload["synthetic"])
        for scenario in payload["scenarios"]:
            self.assertTrue(math.isfinite(scenario["midpoint_derivative_rmse_deg_s"]))
        self.assertNotIn("<script", artifacts["synthetic_noise_benchmark.html"])
        self.assertNotIn('src=', artifacts["synthetic_noise_benchmark.html"])


if __name__ == "__main__":
    unittest.main()
