"""Deterministic synthetic benchmark; no real-world accuracy claims or network calls."""

import json
import math
from pathlib import Path
from html import escape

from researchkit import VERSION, analyze_angles, _svg_plot


def benchmark_scenarios():
    """Compare finite differences with the known instantaneous midpoint derivative.

    Finite differences are interval-average rates. They are not expected to equal
    the instantaneous midpoint derivative exactly, especially across long gaps.
    This simulation quantifies that distinction, not clinical measurement error.
    """
    scenarios = []
    for gap in (False, True):
        times = [i / 20 for i in range(201) if not (gap and 4 < i / 20 < 4.8)]
        clean = [110 + 50 * math.cos(math.pi * t) for t in times]
        midpoints = [a + (b - a) / 2 for a, b in zip(times, times[1:])]
        reference = [-50 * math.pi * math.sin(math.pi * t) for t in midpoints]
        for noise in (False, True):
            angles = [a + (0.4 * math.sin(12 * math.pi * t) if noise else 0)
                      for a, t in zip(clean, times)]
            velocities = [(b - a) / (t1 - t0) for a, b, t0, t1 in
                          zip(angles, angles[1:], times, times[1:])]
            rmse = math.sqrt(sum((v - ref) ** 2 for v, ref in zip(velocities, reference)) / len(reference))
            summary = analyze_angles(times, angles, 0.2)
            name = ("gap" if gap else "regular") + ("_noisy" if noise else "_clean")
            scenarios.append({"scenario": name, "noise_amplitude_deg": 0.4 if noise else 0.0,
                              "samples": len(times), "midpoint_derivative_rmse_deg_s": rmse,
                              "peak_absolute_velocity_deg_s": summary["peak_absolute_velocity_deg_s"],
                              "intervals_above_0_2_s": summary["sampling"]["intervals_above_threshold"],
                              "midpoints": midpoints, "velocities": velocities,
                              "reference_derivative": reference})
    return scenarios


def benchmark_artifacts():
    scenarios = benchmark_scenarios()
    metrics = [{k: v for k, v in s.items() if k not in
                ("midpoints", "velocities", "reference_derivative")} for s in scenarios]
    # Python versions and platform math libraries can differ in the last few
    # binary digits. Publish an explicit precision while retaining full-precision
    # calculations and the independent analytic checks in benchmark_scenarios.
    metrics = [{key: float(format(value, ".12g")) if isinstance(value, float) else value
                for key, value in row.items()} for row in metrics]
    description = {
        "synthetic": True, "version": VERSION,
        "published_metric_precision": "12 significant decimal digits; calculations retain full precision",
        "angle_formula": "110 + 50*cos(pi*t) degrees",
        "instantaneous_derivative_formula": "-50*pi*sin(pi*t) degrees/second",
        "noise_formula": "0.4*sin(12*pi*t) degrees when enabled",
        "sample_interval_s": 0.05, "duration_s": 10,
        "gap_definition": "Omit samples where 4 < t < 4.8 seconds",
        "rmse_reference": "Known instantaneous derivative evaluated at each retained interval midpoint",
        "interpretation": "Finite differences are interval averages; mismatch includes discretization, gaps, and optional synthetic noise. No clinical accuracy claim.",
        "scenarios": metrics,
    }
    table = ''.join('<tr>' + ''.join(f'<td>{escape(str(row[key])) if key == "scenario" else format(row[key], ".6g")}</td>'
                     for key in ("scenario", "samples", "noise_amplitude_deg", "midpoint_derivative_rmse_deg_s",
                                 "peak_absolute_velocity_deg_s", "intervals_above_0_2_s")) + '</tr>' for row in metrics)
    panels = []
    for scenario in scenarios:
        panels.append(_svg_plot(scenario["midpoints"], scenario["velocities"],
                                scenario["scenario"] + ": finite-difference rate", "Signed velocity (deg/s)", (-180, 180)))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="1270" viewBox="0 0 800 1270" '
           'role="img" aria-label="Four synthetic noise and sampling scenarios">'
           '<rect width="800" height="1270" fill="white"/>'
           '<style>text{font:13px sans-serif;fill:#263e56}.chart-title{font-size:17px;font-weight:700}</style>'
           '<text x="82" y="28" style="font-size:22px;font-weight:700">Synthetic noise and sampling comparison</text>'
           '<text x="82" y="55">Same invented motion; common velocity scale across all four panels.</text>'
           '<text x="82" y="77">Noise and gaps can change derived rates. This is not clinical validation.</text>' +
           ''.join(panel.replace('<svg ', f'<svg x="0" y="{95 + i*290}" width="800" height="290" ', 1)
                   for i, panel in enumerate(panels)) + '</svg>')
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
            '<title>Synthetic noise and sampling benchmark</title>'
            '<style>body{font:16px system-ui;color:#182b40;max-width:1000px;margin:auto;padding:24px}'
            'table{border-collapse:collapse;width:100%}td,th{padding:8px;border:1px solid #d7dfe8;text-align:left}'
            'svg{width:100%;height:auto}p{line-height:1.6}</style></head><body>'
            f'<h1>Synthetic noise and sampling benchmark</h1><p>Aria Research Toolkit v{VERSION}. All values are invented.</p>'
            '<p>Motion: 110 + 50 cos(pi t) degrees. Optional deterministic noise: 0.4 sin(12 pi t) degrees. '
            'Regular sampling: every 0.05 seconds for 10 seconds. Gap scenarios omit samples strictly between 4 and 4.8 seconds.</p>'
            '<p>RMSE compares finite-difference interval-average rates with the known instantaneous derivative '
            'at interval midpoints. Those quantities differ by definition over finite intervals. The comparison '
            'illustrates discretization and noise sensitivity; it does not estimate clinical accuracy.</p>'
            '<div style="overflow-x:auto"><table><thead><tr><th>Scenario</th><th>Samples</th><th>Noise amplitude (deg)</th>'
            '<th>Midpoint-derivative RMSE (deg/s)</th><th>Peak absolute rate (deg/s)</th><th>Intervals &gt;0.2 s</th></tr></thead>'
            '<tbody>' + table + '</tbody></table></div>' + svg +
            '<p>Each scenario has equal weighting per retained interval in the RMSE calculation, not weighting '
            'by elapsed time. No filtering, interpolation, discarded rows beyond the specified gap, or fitted model is used.</p>'
            '</body></html>')
    return {"synthetic_noise_benchmark.json": json.dumps(description, indent=2, allow_nan=False) + "\n",
            "synthetic_noise_benchmark.html": html, "synthetic_noise_preview.svg": svg}


if __name__ == "__main__":
    for name, content in benchmark_artifacts().items():
        Path(__file__).with_name(name).write_text(content, encoding="utf-8")
    print("Regenerated synthetic noise benchmark artifacts")
