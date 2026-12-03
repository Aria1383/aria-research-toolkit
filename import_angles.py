"""Map explicitly selected CSV columns and units into a validated angle workflow."""

import argparse
import csv
import io
import json
import math
from pathlib import Path

from researchkit import VERSION, analyze_angles, render_angle_report, write_new_outputs

TIME_SCALES = {"s": 1.0, "ms": 0.001, "us": 0.000001}
DELIMITERS = {"comma": ",", "semicolon": ";", "tab": "\t"}


def import_angle_rows(stream, time_column, angle_column, time_unit, angle_unit,
                      delimiter=","):
    """Retain all observations and only the selected time/angle columns.

    Headers are exact and case-sensitive. Unselected fields are not interpreted.
    Units and column choices are explicit; no sorting, filtering, calibration,
    missing-value repair, or angle-convention transformation is performed.
    Errors identify physical CSV lines and field roles without echoing cells.
    """
    if time_unit not in TIME_SCALES or angle_unit not in ("deg", "rad"):
        raise ValueError("Select supported time and angle units explicitly")
    if delimiter not in DELIMITERS.values():
        raise ValueError("Select comma, semicolon, or tab delimiter")
    if not time_column or not angle_column or time_column == angle_column:
        raise ValueError("Select two distinct nonempty column names")
    reader = csv.reader(stream, delimiter=delimiter, strict=True)
    rows = []
    try:
        header = next(reader, [])
        if header:
            header[0] = header[0].removeprefix("\ufeff")
        if not header or any(not h.strip() for h in header) or len(set(header)) != len(header):
            raise ValueError("CSV requires nonempty unique column headers")
        if time_column not in header or angle_column not in header:
            raise ValueError("Selected columns were not found; check exact names and delimiter")
        ti, ai = header.index(time_column), header.index(angle_column)
        previous = None
        for cells in reader:
            line = reader.line_num
            if len(cells) != len(header):
                raise ValueError(f"CSV line {line}: incorrect number of fields")
            numbers = []
            for index, role in ((ti, "time"), (ai, "angle")):
                try:
                    value = float(cells[index].strip())
                except ValueError:
                    raise ValueError(f"CSV line {line}: selected {role} must be numeric") from None
                if not math.isfinite(value):
                    raise ValueError(f"CSV line {line}: selected {role} must be finite")
                numbers.append(value)
            time = numbers[0] * TIME_SCALES[time_unit]
            angle = math.degrees(numbers[1]) if angle_unit == "rad" else numbers[1]
            if not math.isfinite(time) or not math.isfinite(angle):
                raise ValueError(f"CSV line {line}: unit conversion overflow")
            if not 0 <= angle <= 180:
                raise ValueError(f"CSV line {line}: converted interior angle must be between 0 and 180 degrees")
            if previous is not None and time <= previous:
                raise ValueError(f"CSV line {line}: converted time must strictly increase")
            rows.append({"time_s": time, "angle_deg": angle})
            previous = time
    except csv.Error:
        raise ValueError(f"CSV line {reader.line_num}: malformed CSV") from None
    # Reuse the existing numerical checks, including finite intervals and rates.
    analyze_angles([r["time_s"] for r in rows], [r["angle_deg"] for r in rows])
    return rows, len(header) - 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--time-column", required=True)
    parser.add_argument("--angle-column", required=True)
    parser.add_argument("--time-unit", choices=tuple(TIME_SCALES), required=True)
    parser.add_argument("--angle-unit", choices=("deg", "rad"), required=True)
    parser.add_argument("--delimiter", choices=tuple(DELIMITERS), default="comma")
    parser.add_argument("--output-csv", type=Path, help="New two-column CSV; never overwrite")
    parser.add_argument("--html-report", type=Path, help="Optional new offline report")
    parser.add_argument("--gap-threshold-s", type=float)
    parser.add_argument("--synthetic", action="store_true", help="Label invented data only")
    parser.add_argument("--check-only", action="store_true", help="Validate and summarize without writing files")
    args = parser.parse_args()
    if args.check_only and (args.output_csv or args.html_report):
        parser.error("Check-only cannot be combined with output destinations")
    if not args.check_only and not args.output_csv:
        parser.error("Provide --output-csv or use --check-only")
    try:
        with args.csv_file.open(encoding="utf-8-sig", newline="") as stream:
            rows, ignored = import_angle_rows(stream, args.time_column, args.angle_column,
                                              args.time_unit, args.angle_unit, DELIMITERS[args.delimiter])
        times, angles = [r["time_s"] for r in rows], [r["angle_deg"] for r in rows]
        result = analyze_angles(times, angles, args.gap_threshold_s)
        result["import"] = {"toolkit_version": VERSION, "source_time_unit": args.time_unit,
                            "source_angle_unit": args.angle_unit, "delimiter": args.delimiter,
                            "discarded_column_count": ignored, "rows_dropped": 0,
                            "check_only": args.check_only}
        outputs = []
        if args.output_csv:
            buffer = io.StringIO(newline="")
            writer = csv.DictWriter(buffer, fieldnames=("time_s", "angle_deg"), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            outputs.append((args.output_csv, buffer.getvalue()))
        if args.html_report:
            outputs.append((args.html_report, render_angle_report(times, angles, args.gap_threshold_s, args.synthetic)))
        payload = json.dumps(result, indent=2, allow_nan=False)
        try:
            write_new_outputs(outputs)
        except FileExistsError:
            parser.error("Output already exists; choose new output filenames")
        except OSError:
            parser.error("Cannot write outputs; check directories and permissions")
    except OSError:
        parser.error("Cannot read input CSV; check path and permissions")
    except UnicodeError:
        parser.error("Input CSV must use UTF-8 encoding")
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(payload)


if __name__ == "__main__":
    main()
