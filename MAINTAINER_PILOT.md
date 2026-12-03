# Running the researcher pilot

## Before inviting anyone

- Reproduce the [pilot tasks](PILOT.md) on the pinned release and a clean environment.
- Establish an agreed private response channel before inviting anyone who needs one. No private form is currently deployed.
- Keep the prospect list, contact details, identity mapping, raw responses, and consent records outside the public repository. The private workbook is not a public adoption record.
- Start with five voluntary usability sessions, including at least two people outside the immediate group and one Windows user. Do not imply institutional sponsorship.

Expand only if at least four of five can complete a task without author intervention and no correctness/privacy blocker remains. If that fails, fix the tool and repeat with new volunteers. The threshold is an operational decision, not clinical validation.

## Recruitment and capacity

Use genuine professional introductions and individually relevant invitations. Prioritize hands-on researchers over famous names. Contact one person per lab first; seek a referral before approaching another member of the same group. Verify current professional contact routes. The 50 sourced private prospects are unconfirmed leads, not participants.

After the five-session gate, use a first wave of 15 relevant invitations. Triage feedback before further waves. Seek voluntary referrals and permitted opt-in research-software venues. One appropriate follow-up after 7-10 days is enough; stop after a decline or request to stop. Do not automatically message people from a list.

The target is 50 completed distinct users, not 50 invitations. Planning example only: 250 invitations x 25% acceptance x 80% completion = 50 completions. These assumed rates are not observations or a recommendation for bulk unsolicited messages. Measure response first. Extend the schedule if needed. Allow roughly 20 minutes of coordination per completed trial, about 17 hours for 50, plus fixes and office hours.

## Feedback handling

1. Assign one stable private ID per real participant. Verify the research role with an institutional listing or direct professional confirmation. Never assign fictional people to slots.
2. Record the command/version/task/date and evidence of personal execution. Keep setup/conversion time separate from runtime. A failed run plus feedback can be a completed trial; track success separately.
3. Triage P0 incorrect output or disclosure immediately and pause recruitment; P1 inability to complete before the next wave; P2 confusing instructions; P3 optional improvements. Aim for an initial response within three working days when feasible, without promising an SLA.
4. Reproduce with synthetic data. Create a sanitized public issue only when appropriate. Record fix/PR, release, and reporter-confirmed resolution. Retain negative observations in aggregates.
5. Ask about a later actual run only with permission. Do not relabel intent as repeat adoption.

Offer meaningful contributions that follow an actual need: independently derived numerical examples, clearer instructions, or an adapter with explicit units/confidence/missingness rules. Review for utility and correctness. Do not require a PR, offer benefits for positive feedback, or split work to inflate contributor counts.

## Publication and privacy

Separate permission for anonymous paraphrases, exact quotes, names/affiliations, and named contributor acknowledgment. Default to no permission. Store the approved wording and consent date privately. Honor withdrawal before publication. Review contact details after 90 days and remove what is no longer needed while respecting agreed evidence retention.

Update [ADOPTION.md](ADOPTION.md) only after a manual evidence review. Report date windows, denominators, duplicate handling, and the self-selected sample limitation. Private evidence stays private. A genuine private response can support an aggregate count without naming the researcher.

## Invitation draft, not sent

Subject: 15-minute feedback request on an offline movement CSV tool

Hi [Name], I saw your group's work on [specific, verified topic]. I maintain a small open-source Python utility for angle CSVs, sampling gaps, and 2D landmark scaling. I'm testing whether it helps researchers who inspect movement data. Would you or a hands-on researcher in your group be interested in a short trial using synthetic data? It is early and AI-assisted, and frank criticism is useful. No patient data, endorsement, star, or PR is needed. [Project link]. If relevant, I can send one task. Thanks, Aria.

Confirm a safe response route with a willing participant before sending tasks. Use [FEEDBACK.md](FEEDBACK.md) and explain public versus private responses.

## Community notice draft, not posted

Seeking movement-analysis researchers for a voluntary 15-minute trial of an early offline CSV inspection utility. Python 3.10+, synthetic inputs, no package installation. We want criticism about setup, sampling-gap reporting, and coordinate scaling. No star or contribution is required. [Project link]. Reply if interested in the task instructions.

Check venue rules and obtain authorization before posting. This repository does not implement outreach automation, contact collection, or telemetry.
