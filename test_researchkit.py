import math
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

from researchkit import elbow_angle, paired_response, summarize_angles, read_csv, sampling_diagnostics, analyze_angles, render_angle_report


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

    def test_oblique_2d_rotations_about_nonzero_elbow(self):
        # Equal-scale Cartesian coordinates in arbitrary length units.
        # Limb vectors (1, 0) and (1/2, sqrt(3)/2) have unit length and
        # dot product 1/2, hence an independently known angle of 60 degrees.
        points = ((3, -1), (2, -1), (2.5, -1 + math.sqrt(3) / 2))
        for theta in (0, math.pi / 6, -math.pi / 2, math.pi, 2.3):
            c, s = math.cos(theta), math.sin(theta)
            rotated = [(c*x - s*y, s*x + c*y) for x, y in points]
            with self.subTest(theta=theta):
                # Absolute tolerance in degrees, including roundoff from rotation.
                self.assertAlmostEqual(elbow_angle(*rotated), 60, delta=1e-10)

    def test_oblique_3d_composed_rotations(self):
        # Relative to elbow (2,-3,5), vectors a=(1,1,0), b=(1,0,1)
        # satisfy a.b=1 and |a|=|b|=sqrt(2); acos(1/2)=60 degrees.
        # Unlike a rotated xy-plane fixture, the starting vectors use all axes.
        points = ((3, -2, 5), (2, -3, 5), (3, -3, 6))
        for angles in ((0, 0, 0), (0.4, -0.7, 1.2),
                       (-math.pi / 2, math.pi / 3, math.pi), (2.1, 0.8, -1.3)):
            cx, cy, cz = map(math.cos, angles)
            sx, sy, sz = map(math.sin, angles)
            rotated = []
            for x, y, z in points:
                y, z = cx*y - sx*z, sx*y + cx*z  # x rotation
                x, z = cy*x + sy*z, -sy*x + cy*z  # y rotation
                x, y = cz*x - sz*y, sz*x + cz*y  # z rotation
                rotated.append((x, y, z))
            with self.subTest(angles=angles):
                self.assertAlmostEqual(elbow_angle(*rotated), 60, delta=1e-10)

    def test_degenerate_and_nonfinite_geometry_in_each_point(self):
        for dimension in (2, 3):
            origin = (0,) * dimension
            unit = (1,) + (0,) * (dimension - 1)
            for points in ((origin, origin, unit), (unit, origin, origin),
                           (origin, origin, origin)):
                with self.subTest(points=points), self.assertRaises(ValueError):
                    elbow_angle(*points)
            for point_index in range(3):
                for axis in range(dimension):
                    for value in (math.nan, math.inf, -math.inf):
                        points = [list(unit), list(origin), [0, 1] + [0] * (dimension - 2)]
                        points[point_index][axis] = value
                        with self.subTest(dimension=dimension, point=point_index,
                                          axis=axis, value=value):
                            with self.assertRaisesRegex(ValueError, "finite"):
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



class WorkflowTests(unittest.TestCase):
    def test_bundled_demo_is_reproducible(self):
        from make_demo import demo_artifacts
        import xml.etree.ElementTree as ET
        root = Path(__file__).resolve().parent
        for name, content in demo_artifacts().items():
            self.assertEqual((root / name).read_text(encoding="utf-8"), content)
        ET.fromstring((root / 'synthetic_preview.svg').read_text(encoding="utf-8"))

    def test_bundled_gap_example(self):
        source = Path(__file__).with_name('synthetic_irregular_angles.csv')
        with source.open(newline='') as stream:
            rows = read_csv(stream, 'angles')
        result = analyze_angles([r['time_s'] for r in rows], [r['angle_deg'] for r in rows], 0.2)
        self.assertEqual(result['samples'], 186)
        self.assertAlmostEqual(result['sampling']['max_interval_s'], 0.8)
        self.assertEqual(result['sampling']['intervals_above_threshold'], 1)

    def test_sampling_irregular_hand_calculation(self):
        result = sampling_diagnostics([0, 0.5, 2], 1.0)
        self.assertEqual(result["min_interval_s"], 0.5)
        self.assertEqual(result["median_interval_s"], 1.0)
        self.assertEqual(result["max_interval_s"], 1.5)
        self.assertEqual(result["intervals_above_threshold"], 1)

    def test_two_samples_and_strict_threshold(self):
        result = sampling_diagnostics([0, 1], 1)
        self.assertEqual(result["intervals_above_threshold"], 0)
        self.assertEqual(result["min_interval_s"], result["median_interval_s"])
        self.assertEqual(result["median_interval_s"], result["max_interval_s"])

    def test_no_implicit_quality_threshold(self):
        result = sampling_diagnostics([0, 1, 20])
        self.assertIsNone(result["gap_threshold_s"])
        self.assertIsNone(result["intervals_above_threshold"])

    def test_invalid_sampling(self):
        for times in ([], [0], [0, 0], [1, 0], [0, math.inf], [-1e308, 0, 1e308]):
            with self.subTest(times=times), self.assertRaises(ValueError):
                sampling_diagnostics(times)
        for threshold in (0, -1, math.nan, math.inf):
            with self.subTest(threshold=threshold), self.assertRaises(ValueError):
                sampling_diagnostics([0, 1], threshold)

    def test_diagnostics_preserve_endpoints(self):
        times, angles = [0, 0.5, 2], [180, 90, 180]
        summary = summarize_angles(times, angles)
        combined = analyze_angles(times, angles, 0.75)
        self.assertEqual(summary, {k: combined[k] for k in summary})
        self.assertEqual(combined["samples"], 3)

    def test_oblique_geometry_under_rotation(self):
        # Dot((1,0),(1/2,sqrt(3)/2)) = 1/2, so angle = 60 degrees.
        a, e, b = (1, 0), (0, 0), (0.5, math.sqrt(3)/2)
        def rotate(p):
            c, s = math.cos(0.73), math.sin(0.73)
            return (p[0]*c-p[1]*s, p[0]*s+p[1]*c)
        self.assertAlmostEqual(elbow_angle(a, e, b), 60, places=10)
        self.assertAlmostEqual(elbow_angle(*map(rotate, (a,e,b))), 60, places=10)
        # Rotation about x-axis takes (x,y,0) to (x,y*cos(q),y*sin(q)).
        def rotate3(p):
            return (p[0], p[1]*math.cos(0.91), p[1]*math.sin(0.91))
        self.assertAlmostEqual(elbow_angle(*map(rotate3, (a,e,b))), 60, places=10)

    def test_report_is_deterministic_and_self_contained(self):
        text = render_angle_report([0, 0.5, 2], [180, 90, 180], 1, True)
        self.assertEqual(text, render_angle_report([0, 0.5, 2], [180, 90, 180], 1, True))
        self.assertEqual(text.count('<svg '), 3)
        self.assertEqual(text.count('<polyline '), 3)
        self.assertIn('Synthetic demonstration', text)
        self.assertIn('1 interval(s)', text)
        self.assertIn('default-src', text)
        self.assertNotIn('<script', text)
        self.assertNotIn('src=', text)
        self.assertNotIn('href=', text)
        self.assertNotIn('subject_id', text)

    def test_report_has_explicit_label_and_constant_signal(self):
        text = render_angle_report([100, 101], [90, 90])
        self.assertIn('Local analysis report', text)
        self.assertIn('No gap threshold selected', text)
        self.assertNotIn('nan', text)
        self.assertNotIn('inf,', text)

    def test_cli_report_and_no_overwrite(self):
        script = Path(__file__).with_name('researchkit.py')
        source = script.with_name('synthetic_angles.csv')
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / 'report.html'
            command = [sys.executable, str(script), 'angles', str(source),
                       '--html-report', str(report), '--gap-threshold-s', '0.75', '--synthetic']
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['sampling']['intervals_above_threshold'], 0)
            self.assertIn('Synthetic demonstration', report.read_text(encoding="utf-8"))
            before = report.read_bytes()
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn('Report already exists', result.stderr)
            self.assertEqual(report.read_bytes(), before)

    def test_response_command_rejects_angle_options(self):
        script = Path(__file__).with_name('researchkit.py')
        source = script.with_name('synthetic_responses.csv')
        result = subprocess.run([sys.executable,str(script),'responses',str(source),
                                 '--gap-threshold-s','1'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, '')
        self.assertIn('only to the angles command', result.stderr)


if __name__ == "__main__":
    unittest.main()

