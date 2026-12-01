"""Regenerate only the bundled synthetic preview artifacts; no network access."""
from pathlib import Path
import re
from researchkit import read_csv, render_angle_report


def demo_artifacts():
    root = Path(__file__).resolve().parent
    with (root / "synthetic_irregular_angles.csv").open(newline="", encoding="utf-8") as stream:
        rows = read_csv(stream, "angles")
    html = render_angle_report([r["time_s"] for r in rows],
                               [r["angle_deg"] for r in rows], 0.2, True)
    charts = re.findall(r"<svg .*?</svg>", html)
    panels = []
    for i, chart in enumerate(charts):
        chart = chart.replace('<svg ', f'<svg x="0" y="{92 + i*290}" width="800" height="290" ', 1)
        panels.append(chart)
    preview = ('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="990" '
               'viewBox="0 0 800 990" role="img" aria-label="Synthetic movement recording with a deliberate sampling gap">'
               '<rect width="800" height="990" fill="white"/>'
               '<style>text{font:13px sans-serif;fill:#263e56}.chart-title{font-weight:700;font-size:17px}</style>'
               '<text x="82" y="30" style="font-size:22px;font-weight:700">Synthetic signal inspection</text>'
               '<text x="82" y="55">186 invented observations | 10 seconds | one interval above 0.2 seconds</text>'
               '<text x="82" y="77">No clinical validation. Lines connect observed samples; no interpolation is applied.</text>'
               + ''.join(panels) + '</svg>')
    return {"synthetic_report.html": html, "synthetic_preview.svg": preview}


if __name__ == "__main__":
    for name, content in demo_artifacts().items():
        Path(__file__).with_name(name).write_text(content, encoding="utf-8")
    print("Regenerated bundled synthetic HTML and SVG previews")
