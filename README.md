# Aria Research Toolkit

Inspect movement recordings before interpreting their summary statistics.
The toolkit turns an angle CSV into a numerical summary and a standalone visual
report showing the signal, adjacent-sample velocity, and observed sampling
intervals. It also provides descriptive summaries for paired baseline/post data.

Python 3.10 or newer. No runtime dependencies. All bundled datasets are synthetic.
This is an AI-assisted research utility, not original study software or a clinically
validated measurement system. External adoption has not been established.

![Synthetic recording with a deliberate sampling gap](synthetic_preview.svg)

## Try a complete workflow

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
`aria-research`, with the same arguments. Reports and sampling options apply only
to the `angles` command. The `--synthetic` flag is a label for invented data; it
does not verify whether a dataset is synthetic.

## Python API

| Function | Input | Output |
| --- | --- | --- |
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
runs on Python 3.10, 3.12, and 3.13. Test results support software behavior;
they do not establish clinical validity or measurement reliability.

## Contribute

Read [CONTRIBUTING.md](CONTRIBUTING.md). Useful next work includes an independently
checked noise-sensitivity example and an adapter for a documented coordinate
format with explicit scaling. Discuss methodological assumptions before coding.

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
