# Contributing

Open an issue explaining a real user problem and a minimal synthetic example.
For numerical changes, include units, assumptions, independently checked expected
values, and relevant edge cases. Run `python -m unittest discover -v` before
submitting a pull request.

Only submit material you have permission to release. Use synthetic examples.
Do not attach participant data, videos, internal documents, credentials, or
institutional software. Keep public error reports limited to synthetic inputs.

Useful contributions include independently derived numerical examples, documentation of sampling limitations,
and documented pose-export adapters with explicit axis scaling, confidence, and missingness rules. Discuss major changes first.
Contributions are reviewed for correctness and utility.


## Researcher feedback and first contributions

Start with [PILOT.md](PILOT.md) for a short synthetic-data trial. Use the researcher
feedback or bug report template when opening an issue. All issues are public;
use only non-sensitive synthetic reproductions. Feedback does not require a PR.

For a PR, explain the real user problem, what changed, and how it was checked.
Report units, coordinate conventions, sampling assumptions, and limitations when
relevant. Numerical changes need independently checked expectations. Keep each
change meaningful; do not split work to inflate contribution counts. The
maintainer will review usefulness and correctness before merging.

See [ADOPTION.md](ADOPTION.md) for how actual usage and unique external
contributions are documented. Names, affiliations, and quotes are not republished
as testimonials without separate permission. [MAINTAINER_PILOT.md](MAINTAINER_PILOT.md)
describes triage and privacy handling.
