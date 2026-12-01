"""Explicit, dependency-free computations with strict input validation."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev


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
    velocities = [(b - a) / d for a, b, d in zip(angles, angles[1:], dt)]
    if not all(math.isfinite(v) for v in velocities):
        raise ValueError("Angular velocity overflow")
    return {
        "samples": len(angles),
        "duration_s": times[-1] - times[0],
        "observed_angle_range_deg": max(angles) - min(angles),
        "peak_absolute_velocity_deg_s": max(map(abs, velocities)),
        "signed_velocity_range_deg_s": max(velocities) - min(velocities),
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
        values = (da, db, db - da, 100 * da / a0, 100 * db / b0)
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Response calculation overflow")
        pairs.append(dict(zip(("a_change", "b_change", "difference_b_minus_a",
                               "a_percent_change", "b_percent_change"), values)))
    if len(pairs) < 2:
        raise ValueError("At least two complete subject pairs required")
    differences = [p["difference_b_minus_a"] for p in pairs]
    return {
        "n_pairs": len(pairs),
        "mean_a_change": mean(p["a_change"] for p in pairs),
        "mean_b_change": mean(p["b_change"] for p in pairs),
        "mean_difference_b_minus_a": mean(differences),
        "sd_difference": stdev(differences),
        "mean_a_percent_change": mean(p["a_percent_change"] for p in pairs),
        "mean_b_percent_change": mean(p["b_percent_change"] for p in pairs),
    }


def read_csv(stream, command):
    """Read a strict schema; errors identify lines/fields without echoing values.

    Column order may vary. Blank records, extra columns, incomplete rows,
    invalid values, and duplicate subject IDs are rejected, not dropped.
    """
    schemas = {
        "angles": ("time_s", "angle_deg"),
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("angles", "responses"))
    parser.add_argument("csv_file", type=Path)
    args = parser.parse_args()
    try:
        with args.csv_file.open(newline="", encoding="utf-8-sig") as stream:
            rows = read_csv(stream, args.command)
        if args.command == "angles":
            result = summarize_angles([r["time_s"] for r in rows],
                                      [r["angle_deg"] for r in rows])
        else:
            result = paired_response(rows)
    except OSError:
        parser.error("Cannot read input CSV; check the path and access permissions")
    except UnicodeError:
        parser.error("Input CSV must use UTF-8 encoding")
    except (KeyError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
