# Aria Research Toolkit

Small Python utilities for inspecting elbow-angle signals and paired baseline/post
responses. Requires Python 3.10 or newer; no runtime dependencies.

This is an early, AI-assisted implementation using synthetic examples only. It is
not a reproduction of any study's original software and has no clinical validation.

## Quick start

```sh
python researchkit.py angles synthetic_angles.csv
python researchkit.py responses synthetic_responses.csv
python -m unittest discover -v
```

Optional installation: `python -m pip install .`. The installed command is
`aria-research angles synthetic_angles.csv`.

## Functions

| Function | Input | Output |
| --- | --- | --- |
| `elbow_angle` | Shoulder, elbow, wrist coordinates in 2D or 3D | Interior elbow angle in degrees |
| `summarize_angles` | Times in seconds and angles in degrees | Observed range and adjacent-sample velocity summaries |
| `paired_response` | Complete subject pairs, baseline/post in A and B | Descriptive paired-change summaries |

## Angle conventions

A straight arm is 180 degrees. Points must share a Cartesian coordinate system
with equal axis scales. Rescale normalized image coordinates before use. A 2D
projected angle is not necessarily the anatomical 3D angle.

The CSV columns are `time_s,angle_deg`. Times must strictly increase and angles
must be between 0 and 180 degrees. Velocity is the difference between adjacent
angles divided by their time interval. No smoothing, interpolation, pose
estimation, or cycle detection is applied. Noise can dominate velocity estimates.

Peak absolute velocity is `max(abs(velocity))`. Signed velocity range is
`max(velocity)-min(velocity)`. These are different endpoints. The synthetic example
produces a 120-degree observed range, 120 degrees/second peak absolute velocity,
and 240 degrees/second signed velocity range.

## Paired-response conventions

CSV columns: `subject_id,a_baseline,a_post,b_baseline,b_post`. Each row is one
complete pair; IDs must be nonempty and unique. Values must be finite and the two
baselines must be positive. Both conditions must use the same units.

For each subject, change is post minus baseline. The comparison is change B minus
change A. The reported sample SD uses n-1; percentages are averaged across
individual subjects. At least two pairs are required. No missing rows are
silently dropped. The synthetic example has three pairs and mean difference 1/3
input units. These numbers are demonstrations, not research findings.

No p-values, confidence intervals, equivalence testing, crossover period effects,
or clinical interpretations are supplied. Define measurement windows externally.

## Contributions and next steps

Read [CONTRIBUTING.md](CONTRIBUTING.md). Priorities are independent numerical
review, better sampling diagnostics and additional geometry tests. Any future
coordinate adapter needs explicit units and synthetic validation cases.

## Privacy and scope

All included data are invented. This repository contains no patient data,
unpublished results, collaborator details, internal research documents, or
original institutional code. Keep examples and public issues synthetic.

The tool runs locally and contains no telemetry or network calls. Computed JSON
is written to standard output. CSV validation errors identify the line and expected field without repeating raw
cell values. Header mismatches, blank records, malformed quotes, missing cells,
extra columns, and invalid numerical inputs are rejected. Column order may vary.
Review any error report before posting it publicly.

## License

[MIT](LICENSE). No adoption metrics or clinical performance claims are made.
