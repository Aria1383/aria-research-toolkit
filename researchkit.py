"""Explicit, dependency-free computations with strict input validation."""

import argparse
import csv
from html import escape
import json
import math
import os
from pathlib import Path
from statistics import mean, median, stdev

VERSION = "0.3.0"


def _finite(values):
    values = tuple(float(v) for v in values)
    if not all(math.isfinite(v) for v in values):
        raise ValueError("All values must be finite")
    return values


def elbow_angle(shoulder, elbow, wrist):
    """Interior angle in degrees at elbow from three 2D or 3D points.

    Coordinates must share a Cartesian frame and equal axis scales. A straight
    arm gives 180 degrees. This is not an anatomical calibration or pose model.
    """
    shoulder, elbow, wrist = map(_finite, (shoulder, elbow, wrist))
    if len(elbow) not in (2, 3) or not len(shoulder) == len(elbow) == len(wrist):
        raise ValueError("Points must all have two or all have three coordinates")
    a = tuple(s - e for s, e in zip(shoulder, elbow))
    b = tuple(w - e for w, e in zip(wrist, elbow))
    an, bn = math.hypot(*a), math.hypot(*b)
    if not an or not bn or not math.isfinite(an) or not math.isfinite(bn):
        raise ValueError("Degenerate or overflowing limb segment")
    cosine = sum((x / an) * (y / bn) for x, y in zip(a, b))
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def summarize_angles(times, angles):
    """Observed range and adjacent-sample angular velocities; no filtering.

    Accepts irregular sampling in seconds. Peak absolute velocity is distinct
    from velocity range (maximum signed velocity minus minimum signed velocity).
    Noise and missing intervals can distort both. No cycle detection is done.
    """
    times, angles = _finite(times), _finite(angles)
    if len(times) != len(angles) or len(times) < 2:
        raise ValueError("Provide at least two matched time and angle samples")
    if any(not 0 <= a <= 180 for a in angles):
        raise ValueError("Interior elbow angles must lie between 0 and 180")
    dt = [b - a for a, b in zip(times, times[1:])]
    if any(d <= 0 or not math.isfinite(d) for d in dt):
        raise ValueError("Times must strictly increase with finite intervals")
    if not math.isfinite(times[-1] - times[0]):
        raise ValueError("Total recording duration overflow")
    velocities = [(b - a) / d for a, b, d in zip(angles, angles[1:], dt)]
    if not all(math.isfinite(v) for v in velocities):
        raise ValueError("Angular velocity overflow")
    velocity_range = max(velocities) - min(velocities)
    if not math.isfinite(velocity_range):
        raise ValueError("Signed velocity range overflow")
    return {
        "samples": len(angles),
        "duration_s": times[-1] - times[0],
        "observed_angle_range_deg": max(angles) - min(angles),
        "peak_absolute_velocity_deg_s": max(map(abs, velocities)),
        "signed_velocity_range_deg_s": velocity_range,
    }


def paired_response(rows):
    """Summarize complete subject pairs, condition B minus condition A.

    Each row contains subject_id, a_baseline, a_post, b_baseline, b_post.
    Baselines must be positive for percentage changes. Sample SD uses n-1.
    Returns descriptive summaries only, without CI, p-value, or equivalence claim.
    """
    pairs, seen = [], set()
    for row in rows:
        raw_id = row["subject_id"]
        if raw_id is None:
            raise ValueError("Subject IDs must be nonempty and unique")
        subject = str(raw_id).strip()
        if not subject or subject in seen:
            raise ValueError("Subject IDs must be nonempty and unique")
        seen.add(subject)
        a0, a1, b0, b1 = _finite(row[k] for k in (
            "a_baseline", "a_post", "b_baseline", "b_post"))
        if a0 <= 0 or b0 <= 0:
            raise ValueError("Positive baselines required for percentage change")
        da, db = a1 - a0, b1 - b0
        values = (da, db, db - da, (da / a0) * 100, (db / b0) * 100)
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Response calculation overflow")
        pairs.append(dict(zip(("a_change", "b_change", "difference_b_minus_a",
                               "a_percent_change", "b_percent_change"), values)))
    if len(pairs) < 2:
        raise ValueError("At least two complete subject pairs required")
    differences = [p["difference_b_minus_a"] for p in pairs]
    result = {
        "n_pairs": len(pairs),
        "mean_a_change": mean(p["a_change"] for p in pairs),
        "mean_b_change": mean(p["b_change"] for p in pairs),
        "mean_difference_b_minus_a": mean(differences),
        "sd_difference": stdev(differences),
        "mean_a_percent_change": mean(p["a_percent_change"] for p in pairs),
        "mean_b_percent_change": mean(p["b_percent_change"] for p in pairs),
    }
    if not all(math.isfinite(v) for v in result.values()):
        raise ValueError("Response summary overflow")
    return result


def read_csv(stream, command):
    """Read a strict schema; errors identify lines/fields without echoing values.

    Column order may vary. Blank records, extra columns, incomplete rows,
    invalid values, and duplicate subject IDs are rejected, not dropped.
    """
    schemas = {
        "angles": ("time_s", "angle_deg"),
        "landmarks": ("time_s", "shoulder_x", "shoulder_y", "elbow_x", "elbow_y", "wrist_x", "wrist_y"),
        "responses": ("subject_id", "a_baseline", "a_post", "b_baseline", "b_post"),
    }
    if command not in schemas:
        raise ValueError("Unknown CSV schema")
    required = schemas[command]
    reader = csv.reader(stream, strict=True)
    rows, seen, previous_time = [], set(), None
    try:
        header = next(reader, [])
        if header:
            header[0] = header[0].removeprefix("\ufeff")
        if len(header) != len(required) or set(header) != set(required):
            raise ValueError("CSV header must contain exactly: " + ",".join(required))
        for cells in reader:
            line = reader.line_num
            if len(cells) != len(header):
                raise ValueError(f"CSV line {line}: incorrect number of fields")
            row = dict(zip(header, cells))
            for field in required:
                value = row[field].strip()
                if not value:
                    raise ValueError(f"CSV line {line}: missing {field}")
                if field == "subject_id":
                    if value in seen:
                        raise ValueError(f"CSV line {line}: duplicate subject_id")
                    seen.add(value)
                    row[field] = value
                    continue
                try:
                    numeric = float(value)
                except ValueError:
                    raise ValueError(f"CSV line {line}: {field} must be numeric") from None
                if not math.isfinite(numeric):
                    raise ValueError(f"CSV line {line}: {field} must be finite")
                if field.endswith("_baseline") and numeric <= 0:
                    raise ValueError(f"CSV line {line}: {field} must be positive")
                if field == "angle_deg" and not 0 <= numeric <= 180:
                    raise ValueError(f"CSV line {line}: angle_deg must be between 0 and 180")
                if field == "time_s":
                    if previous_time is not None and numeric <= previous_time:
                        raise ValueError(f"CSV line {line}: time_s must strictly increase")
                    previous_time = numeric
                row[field] = numeric
            rows.append(row)
    except csv.Error:
        raise ValueError(f"CSV line {reader.line_num}: malformed CSV") from None
    if len(rows) < 2:
        raise ValueError("CSV requires at least two complete data rows")
    return rows


def angles_from_landmarks(rows, scale_x=1.0, scale_y=1.0):
    """Convert generic 2D shoulder/elbow/wrist rows to an angle time series.

    No pose model or study code is included. Axis scales map input coordinates
    to equal units: for normalized image coordinates use width and height.
    All rows are retained or the recording is rejected; none are imputed.
    """
    scale_x, scale_y = _finite([scale_x, scale_y])
    if scale_x <= 0 or scale_y <= 0:
        raise ValueError("Coordinate axis scales must be positive")
    output = []
    for index, row in enumerate(rows, 1):
        try:
            time, = _finite([row["time_s"]])
            points = [tuple(_finite([float(row[name + "_x"]) * scale_x,
                                      float(row[name + "_y"]) * scale_y]))
                      for name in ("shoulder", "elbow", "wrist")]
            angle = elbow_angle(*points)
        except (KeyError, TypeError, ValueError, OverflowError):
            raise ValueError(f"Landmark data row {index}: invalid or degenerate coordinates") from None
        output.append({"time_s": time, "angle_deg": angle})
    summarize_angles([r["time_s"] for r in output], [r["angle_deg"] for r in output])
    return output


def write_new_outputs(outputs):
    """Create output files exclusively; remove this call's creations on failure.

    Existing files are never replaced. Multiple outputs are prepared before this
    function is called. Rollback is best effort, not a crash-safe transaction.
    """
    paths = [Path(path) for path, _ in outputs]
    if len({path.resolve() for path in paths}) != len(paths):
        raise ValueError("Output destinations must be distinct")
    created = []
    try:
        for path, content in outputs:
            path = Path(path)
            with path.open("x", encoding="utf-8", newline="") as stream:
                info = os.fstat(stream.fileno())
                created.append((path, info.st_dev, info.st_ino))
                stream.write(content)
    except (OSError, UnicodeError):
        for path, device, inode in reversed(created):
            try:
                current = path.lstat()
                if (current.st_dev, current.st_ino) == (device, inode):
                    path.unlink()
            except OSError:
                pass
        raise


def sampling_diagnostics(times, gap_threshold_s=None):
    """Describe observed intervals, without inferring missing frames or quality.

    A gap means an interval strictly above the caller's threshold. No default
    cutoff is assumed, and no interval is excluded from subsequent calculations.
    """
    times = _finite(times)
    if len(times) < 2:
        raise ValueError("At least two time samples required")
    intervals = [b - a for a, b in zip(times, times[1:])]
    if any(d <= 0 or not math.isfinite(d) for d in intervals):
        raise ValueError("Times must strictly increase with finite intervals")
    if not math.isfinite(times[-1] - times[0]):
        raise ValueError("Total recording duration overflow")
    if gap_threshold_s is not None:
        gap_threshold_s, = _finite([gap_threshold_s])
        if gap_threshold_s <= 0:
            raise ValueError("Gap threshold must be positive")
    return {
        "interval_count": len(intervals),
        "min_interval_s": min(intervals),
        "median_interval_s": median(intervals),
        "max_interval_s": max(intervals),
        "gap_threshold_s": gap_threshold_s,
        "intervals_above_threshold": (
            sum(d > gap_threshold_s for d in intervals)
            if gap_threshold_s is not None else None),
    }


def analyze_angles(times, angles, gap_threshold_s=None):
    """Combine unchanged kinematic summaries with explicit sampling diagnostics."""
    times, angles = _finite(times), _finite(angles)
    result = summarize_angles(times, angles)
    result["sampling"] = sampling_diagnostics(times, gap_threshold_s)
    return result


def _svg_plot(times, values, title, y_label, y_limits=None):
    """Inline SVG chart; supplied values are validated finite before rendering."""
    if len(times) != len(values) or not times:
        raise ValueError("Plot requires matched nonempty sequences")
    times, values = _finite(times), _finite(values)
    x0, x1 = min(times), max(times)
    y0, y1 = y_limits or (min(0.0, min(values)), max(0.0, max(values)))
    if y0 == y1:
        y0, y1 = y0 - 1, y1 + 1
    # Normalize before subtraction to avoid overflow for extreme finite inputs.
    y_scale = max(abs(y0), abs(y1), 1.0)
    def y_position(value):
        return 230 - 170 * ((value / y_scale - y0 / y_scale) /
                            (y1 / y_scale - y0 / y_scale))
    def x_position(value):
        return 82 + 660 * ((value - x0) / (x1 - x0) if x1 != x0 else 0.5)
    coords = " ".join(f"{x_position(t):.3f},{y_position(v):.3f}"
                      for t, v in zip(times, values))
    ticks = []
    for fraction in (0.0, 0.5, 1.0):
        x = 82 + 660 * fraction
        t = x0 * (1 - fraction) + x1 * fraction
        y_value = y0 * (1 - fraction) + y1 * fraction
        y = y_position(y_value)
        ticks.append(f'<text x="{x:.3f}" y="252" text-anchor="middle">{t:.4g}</text>')
        ticks.append(f'<line x1="82" y1="{y:.3f}" x2="742" y2="{y:.3f}" stroke="#d7dfe8"/>')
        ticks.append(f'<text x="74" y="{y+4:.3f}" text-anchor="end">{y_value:.4g}</text>')
    points = "".join(f'<circle cx="{x_position(t):.3f}" cy="{y_position(v):.3f}" r="2.1" fill="#126d87"/>'
                     for t, v in zip(times, values))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 290" '
            f'role="img" aria-label="{escape(title, quote=True)}">'
            f'<title>{escape(title)}</title><text x="82" y="26" class="chart-title">{escape(title)}</text>'
            f'<text x="82" y="47">{escape(y_label)}</text>' + "".join(ticks) +
            '<line x1="82" y1="60" x2="82" y2="230" stroke="#56677a"/>'
            '<line x1="82" y1="230" x2="742" y2="230" stroke="#56677a"/>'
            f'<polyline fill="none" stroke="#126d87" stroke-width="1.5" points="{coords}"/>' + points +
            '<text x="412" y="278" text-anchor="middle">Elapsed time (s)</text></svg>')


def render_angle_report(times, angles, gap_threshold_s=None, synthetic=False):
    """Create a deterministic, standalone HTML report with no external requests.

    The report includes the angle signal and derived velocities, so it may reveal
    sensitive measurements. Keep reports local unless cleared for disclosure.
    It contains no input path or subject identifier.
    """
    times, angles = _finite(times), _finite(angles)
    result = analyze_angles(times, angles, gap_threshold_s)
    elapsed = [t - times[0] for t in times]
    intervals = [b - a for a, b in zip(times, times[1:])]
    # Use overflow-safe midpoints, offset to the elapsed coordinate frame.
    midpoints = [a + (b - a) / 2 for a, b in zip(elapsed, elapsed[1:])]
    velocities = [(b - a) / dt for a, b, dt in zip(angles, angles[1:], intervals)]
    sampling = result["sampling"]
    fields = [
        ("Samples", result["samples"]),
        ("Duration (s)", result["duration_s"]),
        ("Observed angle range (deg)", result["observed_angle_range_deg"]),
        ("Peak absolute velocity (deg/s)", result["peak_absolute_velocity_deg_s"]),
        ("Signed velocity range (deg/s)", result["signed_velocity_range_deg_s"]),
        ("Minimum interval (s)", sampling["min_interval_s"]),
        ("Median interval (s)", sampling["median_interval_s"]),
        ("Maximum interval (s)", sampling["max_interval_s"]),
    ]
    if gap_threshold_s is not None:
        fields.extend([("User-selected interval threshold (s)", sampling["gap_threshold_s"]),
                       ("Intervals strictly above threshold", sampling["intervals_above_threshold"])])
    table = "".join(f'<tr><th scope="row">{escape(k)}</th><td>{v:.6g}</td></tr>' for k, v in fields)
    status = (f'{sampling["intervals_above_threshold"]} interval(s) exceed your selected threshold. '
              'This is a descriptive flag, not a validated quality cutoff.'
              if gap_threshold_s is not None else
              'No gap threshold selected. Inspect the interval chart; no quality classification is assigned.')
    label = "Synthetic demonstration" if synthetic else "Local analysis report"
    plots = (_svg_plot(elapsed, angles, "Observed elbow-angle signal", "Interior angle (deg)", (0, 180)) +
             _svg_plot(midpoints, velocities, "Adjacent-sample angular velocity", "Signed velocity (deg/s)") +
             _svg_plot(midpoints, intervals, "Observed sampling intervals", "Interval duration (s)"))
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
            '<title>Aria Research Toolkit: angle report</title><style>'
            'body{font:16px system-ui,sans-serif;color:#182b40;background:#f3f6f9;margin:0}'
            'main{max-width:1000px;margin:auto;padding:32px}h1{font-size:32px;margin-bottom:8px}'
            '.label{font-weight:700;color:#126d87}section,svg{background:white;border-radius:12px}'
            'section{padding:22px;margin:20px 0}svg{width:100%;height:auto;margin:8px 0}'
            'svg text{font:13px system-ui,sans-serif;fill:#263e56}.chart-title{font-weight:700;font-size:17px}'
            'table{border-collapse:collapse;width:100%}th,td{padding:9px;border-bottom:1px solid #d7dfe8;'
            'text-align:left}th{font-weight:500}td{text-align:right;font-variant-numeric:tabular-nums}'
            '.notice{border-left:4px solid #126d87}p,li{line-height:1.55}'
            '@media print{body{background:white}main{padding:0}svg{break-inside:avoid}}'
            '</style></head><body><main>'
            f'<p class="label">{label} · v{VERSION}</p><h1>Movement signal inspection</h1>'
            '<p>Inspect arithmetic, sampling, and signal shape before interpreting a recording.</p>'
            f'<section class="notice"><h2>Sampling check</h2><p>{escape(status)}</p>'
            '<p>All intervals are retained. Lines connect observations and do not imply measured values between them.</p></section>'
            f'<section><h2>Descriptive summary</h2><table>{table}</table></section>{plots}'
            '<section><h2>How to interpret this report</h2><ul>'
            '<li>Velocity is an adjacent-angle difference divided by its interval, plotted at the interval midpoint.</li>'
            '<li>Long intervals may hide motion; short intervals amplify angle noise. Sampling diagnostics cannot identify all missing frames.</li>'
            '<li>Peak absolute velocity and signed velocity range are distinct quantities.</li>'
            '<li>There is no smoothing, interpolation, cycle detection, camera calibration, or clinical classification.</li>'
            '<li>A projected 2D angle may differ from the anatomical 3D angle.</li></ul></section>'
            '<section><h2>Data handling</h2><p>This report embeds the angle signal and derived measurements. '
            'It does not include the input path or subject identifiers, and makes no network requests. '
            'Treat reports from real measurements as potentially sensitive. The toolkit has no clinical validation.</p></section>'
            '</main></body></html>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"Aria Research Toolkit {VERSION}")
    parser.add_argument("command", choices=("angles", "landmarks", "responses"))
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--gap-threshold-s", type=float,
                        help="Flag angle intervals strictly above this user-selected duration")
    parser.add_argument("--html-report", type=Path,
                        help="Write a local angle report to a new file; existing files are never overwritten")
    parser.add_argument("--synthetic", action="store_true",
                        help="Label the angle report as synthetic; use only for invented data")
    parser.add_argument("--scale-x", type=float, default=1.0,
                        help="Landmark x-coordinate scale (image width for normalized x)")
    parser.add_argument("--scale-y", type=float, default=1.0,
                        help="Landmark y-coordinate scale (image height for normalized y)")
    parser.add_argument("--angles-csv", type=Path,
                        help="Export derived landmark angles to a new CSV file")
    args = parser.parse_args()
    if args.command == "responses" and (args.gap_threshold_s is not None or args.html_report or args.synthetic):
        parser.error("Report and sampling options apply only to the angles command or landmarks command")
    if args.command != "landmarks" and (args.scale_x != 1 or args.scale_y != 1 or args.angles_csv):
        parser.error("Coordinate scale and export options apply only to the landmarks command")
    try:
        with args.csv_file.open(newline="", encoding="utf-8-sig") as stream:
            rows = read_csv(stream, args.command)
        outputs = []
        if args.command == "landmarks":
            rows = angles_from_landmarks(rows, args.scale_x, args.scale_y)
            if args.angles_csv:
                import io
                buffer = io.StringIO(newline="")
                writer = csv.DictWriter(buffer, fieldnames=("time_s", "angle_deg"), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
                outputs.append((args.angles_csv, buffer.getvalue()))
        if args.command in ("angles", "landmarks"):
            times = [r["time_s"] for r in rows]
            angles = [r["angle_deg"] for r in rows]
            result = analyze_angles(times, angles, args.gap_threshold_s)
            if args.command == "landmarks":
                result["coordinate_conversion"] = {
                    "source": "generic_2d_landmarks",
                    "scale_x": args.scale_x,
                    "scale_y": args.scale_y,
                }
            if args.html_report:
                report = render_angle_report(times, angles, args.gap_threshold_s, args.synthetic)
                outputs.append((args.html_report, report))
        else:
            result = paired_response(rows)
        payload = json.dumps(result, indent=2, allow_nan=False)
        try:
            write_new_outputs(outputs)
        except FileExistsError:
            parser.error("Report already exists or another output exists; choose new output filenames")
        except OSError:
            parser.error("Cannot write output; check directories and access permissions")
    except OSError:
        parser.error("Cannot read input CSV; check the path and access permissions")
    except UnicodeError:
        parser.error("Input CSV must use UTF-8 encoding")
    except (KeyError, ValueError, TypeError, OverflowError) as exc:
        parser.error(str(exc))
    print(payload)


if __name__ == "__main__":
    main()

