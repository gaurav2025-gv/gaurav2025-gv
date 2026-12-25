from pathlib import Path
from xml.sax.saxutils import escape

WIDTH = 900
HEIGHT = 210
PILL_HEIGHT = 40
PILL_RADIUS = 20
GAP = 18.0

ROWS = [
    {
        "y": 12,
        "duration": "38s",
        "direction": "left",
        "items": [
            ("Go", "#00add8"),
            ("JavaScript", "#f1e05a"),
            ("TypeScript", "#3178c6"),
            ("Python", "#4b8bbe"),
            ("HTML5", "#e34c26"),
            ("CSS3", "#563d7c"),
            ("SQL", "#38bdf8"),
        ],
    },
    {
        "y": 85,
        "duration": "44s",
        "direction": "right",
        "items": [
            ("Gin", "#00e5ff"),
            ("React", "#61dafb"),
            ("Vite", "#a855f7"),
            ("Node.js", "#22c55e"),
            ("FastAPI", "#05998b"),
            ("Gemini AI", "#8b5cf6"),
            ("PostgreSQL", "#336791"),
            ("MongoDB", "#16a34a"),
        ],
    },
    {
        "y": 158,
        "duration": "40s",
        "direction": "left",
        "items": [
            ("REST APIs", "#fb7185"),
            ("JWT Auth", "#f59e0b"),
            ("AES-256", "#10b981"),
            ("SHA-256", "#06b6d4"),
            ("Axios", "#a78bfa"),
            ("Git", "#f05032"),
            ("GitHub", "#c9d1d9"),
            ("System Design", "#facc15"),
        ],
    },
]


def pill_width(label: str) -> float:
    return round(46.0 + len(label) * 8.6, 1)


def build_group(items: list[tuple[str, str]], y: int) -> tuple[str, float]:
    x = 0.0
    parts: list[str] = []
    for label, color in items:
        w = pill_width(label)
        safe_label = escape(label)
        parts.append(
            f'<g transform="translate({x:.1f},{y})">'
            f'<rect width="{w:.1f}" height="{PILL_HEIGHT}" rx="{PILL_RADIUS}" '
            f'fill="#0d1117" stroke="{color}" stroke-opacity=".7" stroke-width="1.5"/>'
            f'<circle cx="20" cy="20" r="6" fill="{color}">'
            f'<animate attributeName="opacity" values="1;.35;1" dur="2.4s" repeatCount="indefinite"/>'
            f'</circle>'
            f'<text x="34" y="25" fill="#e6edf3" '
            f'font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="14" font-weight="600">'
            f'{safe_label}</text>'
            f'</g>'
        )
        x += w + GAP
    return "".join(parts), round(x, 1)


def build_row(row: dict) -> str:
    group_svg, group_width = build_group(row["items"], row["y"])
    # Repeat enough copies so the marquee never leaves a blank gap across the 900px viewport.
    copies = 2
    while group_width * (copies - 1) < WIDTH:
        copies += 1

    rendered_copies = [group_svg]
    for idx in range(1, copies):
        offset = round(group_width * idx, 1)
        rendered_copies.append(f'<g transform="translate({offset},0)">{group_svg}</g>')

    if row["direction"] == "right":
        anim_from = f"-{group_width} 0"
        anim_to = "0 0"
    else:
        anim_from = "0 0"
        anim_to = f"-{group_width} 0"

    return (
        f'<g><g>'
        f'{"".join(rendered_copies)}'
        f'<animateTransform attributeName="transform" type="translate" '
        f'from="{anim_from}" to="{anim_to}" dur="{row["duration"]}" repeatCount="indefinite"/>'
        f'</g></g>'
    )


def generate_svg(output_path: Path) -> None:
    rows_svg = "\n".join(build_row(row) for row in ROWS)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0d1117"/><stop offset="1" stop-color="#111a2b"/></linearGradient>
<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000"/><stop offset=".08" stop-color="#fff"/><stop offset=".92" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>
<mask id="m"><rect width="{WIDTH}" height="{HEIGHT}" fill="url(#fade)"/></mask>
</defs>
<rect width="{WIDTH}" height="{HEIGHT}" rx="18" fill="url(#bg)"/>
<g mask="url(#m)">
{rows_svg}
</g>
</svg>
"""
    output_path.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    out = Path(__file__).parent / "tech-stack.svg"
    generate_svg(out)
    print(f"Generated {out}")
