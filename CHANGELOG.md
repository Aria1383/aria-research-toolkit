# Changelog

## Unreleased (current main branch)

- Add `import_angles.py` to map selected CSV columns and explicit time/angle units.
- Support comma, semicolon, and tab delimiters; seconds, milliseconds, microseconds;
  degrees and radians. No schema inference, vendor-format claim, or row repair.
- Validate imports before writing and export only canonical time/angle columns.
- Generate an offline report alongside the converted CSV, or validate with check-only.
- Add an invented export and unit-conversion, rejection, privacy, and CLI checks.

## 0.3.0

- Convert generic 2D shoulder/elbow/wrist CSVs to angles with explicit axis scaling.
- Export derived angle CSVs and offline reports without replacing existing files.
- Roll back newly created outputs on a failed multi-output export, best effort.
- Add a reproducible four-scenario noise/sampling comparison with analytic reference.
- Reject overflow in signed velocity range and avoid unnecessary percentage overflow.
- Include applied coordinate scales in landmark-command JSON output.
- Publish synthetic benchmark metrics at a declared precision across Python versions.
- Run hosted tests on Linux and Windows using current official GitHub actions.
- Add a command-line version flag and numerical/integration regression tests.

## 0.2.0

- Add offline angle, velocity, and interval reports.
- Add sampling diagnostics and caller-selected interval thresholds.
- Bundle a synthetic recording with a deliberate gap and regenerable previews.

## 0.1.0

- Initial angle geometry, kinematic summaries, and paired-response utilities.
- Strict CSV validation, synthetic examples, license, and contribution guidance.

All versions are early research previews. No clinical validation or external
adoption is established by this changelog.
