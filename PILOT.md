# Researcher usability pilot

Can a small offline CSV inspection tool save you time before interpreting movement statistics? We are seeking voluntary feedback from researchers who work with movement data, including research assistants, graduate researchers, postdocs, and research software staff.

**Target: 50 distinct completed researcher trials. This is a recruitment goal, not an adoption claim.** See [ADOPTION.md](ADOPTION.md) for the evidence policy and recorded status.

This is an early, AI-assisted research utility. It has not been clinically validated. Frank criticism and failed runs are useful; no star, endorsement, positive review, or contribution is required.

## Start here: about 15 minutes, plus setup

1. Download and extract the [v0.3.0 source archive](https://github.com/Aria1383/aria-research-toolkit/releases/tag/v0.3.0). The trial is pinned to this version so feedback is reproducible.
2. Use Python 3.10 or newer. Open a terminal in the extracted folder. Run `python researchkit.py --version`. Some computers use `python3` instead of `python`; use it consistently if needed. No package installation is required.
3. Choose Task A or B below. Use only the bundled synthetic data. Keep output files local. Existing outputs are intentionally not overwritten, so choose a new filename when retrying.
4. Record setup time, the command, version, operating system/Python version, whether it ran, and your main blocker. Then use the [feedback worksheet](FEEDBACK.md). A failed run is valuable feedback too.

If setup takes more than ten minutes, stop and tell us where it became difficult. You do not need to debug the project for us.

## Task A: identify a sampling gap

```sh
python researchkit.py angles synthetic_irregular_angles.csv --gap-threshold-s 0.2 --synthetic --html-report pilot_A.html
```

Open `pilot_A.html` locally. Find the largest sampling interval and explain whether you would trust a peak velocity estimate across it. Was it clear which output was an interval-average rate?

Check after your attempt: this invented recording has 186 observations, a maximum interval of 0.8 seconds, and one interval greater than the demonstration threshold of 0.2 seconds. The threshold is not a validated quality cutoff. A flag does not repair a gap or change the endpoint.

## Task B: check coordinate scaling

```sh
python researchkit.py landmarks synthetic_landmarks.csv --scale-x 2 --scale-y 1 --angles-csv pilot_B_angles.csv --html-report pilot_B.html --synthetic
```

Inspect the exported angle CSV and local report. Expected angles are 180, 120, 60, 120, 180 degrees, within floating-point rounding. Explain why a frame twice as wide as it is tall needs unequal scaling for normalized coordinates. Would the required input columns be clear for your workflow?

This command starts from coordinates. It does not estimate pose from video, correct perspective, or validate anatomical 3D angles.

## Optional: examine noise sensitivity

Download and open `synthetic_noise_benchmark.html` from the archive. Compare the clean/noisy and regular/gap scenarios. Which output could a reader misinterpret? Viewing the page alone is a review, not evidence that you ran the toolkit. Complete Task A or B to record a tool trial.

## Share feedback safely

Use [FEEDBACK.md](FEEDBACK.md) or the repository's **New issue → Researcher pilot feedback** template. All GitHub issues are public. Do not post contact details, participant identifiers, patient data, unpublished results, private evidence links, internal code, or screenshots containing sensitive information. Even generated HTML can embed measurements.

Public feedback is optional. If you already have an agreed private channel with the maintainer, you can send the same worksheet there. Otherwise, share only a synthetic, non-sensitive report that you are comfortable making public, or defer feedback until a private route is agreed. There is no deployed private form and no automatic enrollment or telemetry.

Using this template does not grant permission to republish your name, affiliation, or quotes elsewhere. Any later attribution requires separate permission. An affiliation is not institutional endorsement. Participation can stop at any time.

## What happens next

The maintainer will triage correctness and privacy problems first, followed by task blockers and unclear instructions. Fixes should link to issues, pull requests, and releases. Later actual reuse may be requested only if you opt in. A willingness to reuse is recorded separately from confirmed repeat use.

The initial checkpoint is five real sessions. Wider recruitment follows only after at least four of those five complete a task without author intervention and no correctness or privacy blocker remains. This is a usability gate, not scientific validation. The 50-person goal has no guaranteed completion date.
