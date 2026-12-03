# Aria Research Toolkit

Inspect movement recordings before interpreting their summary statistics.
The toolkit turns an angle CSV into a numerical summary and a standalone visual
report showing the signal, adjacent-sample velocity, and observed sampling
intervals. It also converts generic 2D landmark coordinates into angles and provides descriptive
summaries for paired baseline/post data.

Python 3.10 or newer. No runtime dependencies. All bundled datasets are synthetic.
This is an AI-assisted research utility, not original study software or a clinically
validated measurement system. External adoption has not been established.

![Synthetic recording with a deliberate sampling gap](synthetic_preview.svg)

## Researcher pilot

Try the [15-minute researcher pilot](PILOT.md) and share [critical feedback](FEEDBACK.md).
The target is 50 distinct completed trials; it is a goal, not a current user count.
See the [recorded status and evidence policy](ADOPTION.md). Participation is voluntary;
no star, endorsement, or contribution is required. Use synthetic examples only.

## Try a complete workflow

### Use your existing CSV export without renaming columns

The current `main` branch includes a CSV importer (not included in the v0.3.0
release archive). Download the current repository to use it. Select your time
and angle columns explicitly and declare their units. This example maps an
invented four-column export with milliseconds and radians into seconds/degrees,
then creates the existing offline report in one command:

```sh
python import_angles.py synthetic_export.csv --time-column Elapsed_ms --angle-column Elbow_rad --time-unit ms --angle-unit rad --output-csv imported_angles.csv --html-report imported_report.html --synthetic
```

Open `imported_report.html` locally. The canonical CSV contains only `time_s`
and `angle_deg`, with all three observations retained. Expected times are
0, 0.5, 2 seconds; angles are 180, 90, 180 degrees; peak absolute velocity is
180 deg/s and signed velocity range is 240 deg/s. Two unselected columns are
discarded. Their values and the source path are not copied into the report or
summary. The measurements themselves can still be sensitive.

To validate your mapping before writing files:

```sh
python import_angles.py synthetic_export.csv --time-column Elapsed_ms --angle-column Elbow_rad --time-unit ms --angle-unit rad --check-only
```

For an approved local export, substitute the filename and exact column names.
Quote names containing spaces. Supported time units are `s`, `ms`, and `us`;
angle units are `deg` and `rad`. Use `--delimiter semicolon` or `--delimiter tab`
when needed. Decimal numbers must use a decimal point; decimal commas, date/time
strings, frame indices, vendor metadata preambles, and multirow headers are not
supported. This is a generic delimited-text adapter, not a tested vendor adapter.

The selected angle must already represent an interior elbow angle in [0, 180]
degrees after conversion. Signed joint angles and flexion-angle conventions are
not automatically transformed. Column names and units are never guessed.
Duplicate/empty headers, missing selected cells, nonfinite numbers, inconsistent
row lengths, non-increasing timestamps, and overflowing calculations reject the
recording. Rows are never silently dropped, sorted, smoothed, or interpolated.
Both output paths must be new and distinct; existing files are protected, with
best-effort rollback if the second output fails. Keep real recordings local and
use `--synthetic` only for invented data.

### Start from an already standardized angle CSV

Download this repository, open a terminal in its folder, and run:

```sh
python researchkit.py angles synthetic_irregular_angles.csv --gap-threshold-s 0.2 --synthetic --html-report my_report.html
```

Open `my_report.html` in your browser. The report works offline. JSON is also
printed to the terminal. Existing report files are never overwritten: choose a
new output filename when repeating the command.

The example contains 186 invented observations spanning 10 seconds, with a
0.8-second sampling interval deliberately created by omitting samples. With the
user-selected threshold of 0.2 seconds, exactly one interval is flagged. The
threshold is a demonstration choice, not a validated quality cutoff. The smaller
`synthetic_angles.csv` contains a hand-checkable five-point example.

Regenerate the bundled previews with `python make_demo.py`.
A generated preview is included as `synthetic_report.html`: download and open it
locally. The report includes three charts, an exact summary table, methodological
limitations, and a description of the data embedded in the file.

## From landmark coordinates to a report

The `landmarks` command accepts one shoulder/elbow/wrist observation per CSV row:

```text
time_s,shoulder_x,shoulder_y,elbow_x,elbow_y,wrist_x,wrist_y
```

It does not estimate landmarks from video. Export or reformat coordinates from
your own permitted source into this schema. All axes must map to equal units.
For normalized image coordinates, supply image width as `--scale-x` and image
height as `--scale-y`. For pixel coordinates with equal axis units, both scales
can remain 1. A 2D projection is not a calibrated anatomical 3D measurement.

The bundled invented example represents a frame twice as wide as it is tall:

```sh
python researchkit.py landmarks synthetic_landmarks.csv --scale-x 2 --scale-y 1 --angles-csv derived_angles.csv --html-report landmark_report.html --synthetic
```

Its expected interior angles are 180, 120, 60, 120, and 180 degrees. An unscaled
calculation gives different angles because x and y would represent unequal
physical units. The JSON includes the applied coordinate scales for traceability.
Derived CSVs contain only timestamps and interior angles. Both exports are created
exclusively; existing files are never replaced. If a multi-output export fails,
files created by that call are removed on a best-effort basis. This rollback is
not a crash-safe transaction. Invalid or degenerate geometry rejects the recording
with a data-row error; no observation is silently removed.

## Synthetic noise-sensitivity comparison

![Four synthetic sampling and noise scenarios](synthetic_noise_preview.svg)

Run `python noise_demo.py` to regenerate the JSON, HTML, and SVG comparison.
Published JSON metrics use 12 significant decimal digits for cross-version
reproducibility; calculations and analytic tests retain full precision.
Every scenario starts with the same invented motion:

- Angle: 110 + 50 cos(pi t) degrees.
- Known instantaneous derivative: -50 pi sin(pi t) degrees/second.
- Optional deterministic angle noise: 0.4 sin(12 pi t) degrees.
- Regular timestamps: every 0.05 seconds for 10 seconds.
- Gap condition: omit timestamps strictly between 4 and 4.8 seconds.

| Scenario | Samples | Midpoint-derivative RMSE (deg/s) | Peak absolute derived rate (deg/s) |
| --- | --- | --- | --- |
| Regular, clean | 201 | 0.114156 | 156.434465 |
| Regular, noisy | 201 | 9.153694 | 164.893263 |
| Gap, clean | 186 | 2.673276 | 156.434465 |
| Gap, noisy | 186 | 9.509674 | 164.893263 |

The comparison uses the known instantaneous derivative at each retained interval
midpoint as its reference. A finite difference is an **interval-average rate**, so
it need not equal the instantaneous midpoint derivative even with no noise.
RMSE weights retained intervals equally, not by elapsed time. These numbers
illustrate discretization and noise sensitivity in this synthetic setup; they
are not estimates of clinical accuracy or general error bounds. All four panels
use the same vertical scale to support comparison.

## Why sampling diagnostics matter

An angular velocity can be arithmetically correct while hiding motion between
widely spaced observations. The report puts interval durations next to the angle
and velocity signals so those intervals are visible. It does not infer what
happened between observations or diagnose the cause of an interval gap.

- No rows are silently dropped or imputed.
- No smoothing, interpolation, or automatic quality cutoff is applied.
- A threshold flag does not change any kinematic endpoint.
- Peak absolute velocity and signed velocity range are explicitly different.

## Other commands

```sh
python researchkit.py angles synthetic_angles.csv
python researchkit.py responses synthetic_responses.csv
python -m unittest discover -v
```

Optional installation: `python -m pip install .`. The installed command is
`aria-research`, with the same arguments. Reports and sampling options apply to the `angles` and `landmarks` commands. The `--synthetic` flag is a label for invented data; it
does not verify whether a dataset is synthetic.

## Python API

| Function | Input | Output |
| --- | --- | --- |
| `angles_from_landmarks` | Generic 2D landmark rows and positive axis scales | Timestamp and interior-angle rows |
| `elbow_angle` | Shoulder, elbow, wrist coordinates in 2D or 3D | Interior angle in degrees |
| `summarize_angles` | Times and interior angles | Original kinematic endpoints |
| `sampling_diagnostics` | Times and optional interval threshold | Min, median, max intervals and optional flag count |
| `analyze_angles` | Times, angles, optional threshold | Kinematic endpoints plus sampling diagnostics |
| `render_angle_report` | Times, angles, optional threshold and synthetic label | Standalone HTML string with three inline SVG charts |
| `paired_response` | Complete paired baseline/post rows | Descriptive paired-change summaries |
| `read_csv` | Text stream and schema name | Strictly validated rows |

## Data conventions

Angle CSV: `time_s,angle_deg`. Times must strictly increase; angles must lie
between 0 and 180 degrees. The observed angle range is max minus min over the
whole recording, not an average cycle range. Velocity is the adjacent-angle
difference divided by its interval, plotted at the interval midpoint. Peak
absolute velocity is max(abs(velocity)); signed velocity range is max(velocity)
minus min(velocity). No filtering or cycle segmentation is applied.

Sampling intervals are consecutive timestamp differences in seconds. A gap flag
means strictly greater than a caller-selected threshold. With no threshold, the
threshold and flag count are null and no classification is assigned. Recording
start times are subtracted in plots; plots show elapsed seconds. Lines connect
observations without asserting measurements between them.

For coordinate inputs, a straight arm is 180 degrees. All axes must have equal
scales in a shared Cartesian frame. Rescale normalized image coordinates before
use. A 2D projected angle can differ from an anatomical 3D angle. The toolkit does
not estimate pose or correct perspective.

Response CSV: `subject_id,a_baseline,a_post,b_baseline,b_post`. Each row is one
complete subject pair. IDs must be nonempty and unique; baselines must be positive;
values must be finite and both conditions must share units. Change is post minus
baseline. The comparison is change B minus change A. Sample SD uses n-1, and
percentage changes are averaged across individuals. At least two pairs are required.
No p-values, confidence intervals, equivalence tests, crossover-period models, or
clinical interpretations are provided.

CSV column order may vary. Duplicate/missing/extra headers, blank records,
malformed quotes, missing cells, extra columns, and invalid numbers are rejected.
Errors identify the line and expected field without repeating raw cell contents.

## Validation

Run `python -m unittest discover -v`. Tests cover analytic geometry, rotation,
irregular sampling, paired arithmetic, invalid inputs, CSV errors, report contents,
CLI output, and protection against overwriting an existing report. GitHub Actions
runs on Python 3.10, 3.12, and 3.13 on Linux and Windows. Test results support software behavior;
they do not establish clinical validity or measurement reliability.

## Contribute

Read [CONTRIBUTING.md](CONTRIBUTING.md). Useful next work includes an independent audit of the synthetic benchmark and a
documented adapter for one specific pose-export format, including confidence and
missingness conventions. Discuss methodological assumptions before coding.

## Privacy and limitations

No patient data, unpublished results, collaborator details, internal research
documents, or institutional code are bundled. Examples and public issue reports
must remain synthetic. The code makes no network calls and includes no telemetry.

Generated HTML includes the angle signal and derived measurements. Although it
omits input filenames and subject identifiers, a real recording can still be
sensitive. Keep reports local unless cleared for disclosure. The bundled HTML
preview is generated solely from the bundled synthetic CSV. `--synthetic` must
not be used to relabel real data.

Report plots use all input observations and may be large for long recordings.
Noise, camera perspective, calibration, and unobserved motion can materially
change interpretation. This utility is not a diagnostic or clinical decision tool.

## License

[MIT](LICENSE).
