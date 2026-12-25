import json
import os
import random
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

WIDTH = 1000
HEIGHT = 460
USERNAME = os.getenv("GITHUB_USERNAME", "gaurav2025-gv")
TOKEN = os.getenv("GITHUB_TOKEN", "")

# Isometric geometry
DX = 10.2
DY = 5.1
ORIGIN_X = 128.0
ORIGIN_Y = 120.0


def fetch_live_github_data(username: str, token: str) -> dict | None:
    if not token:
        return None

    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
              }
            }
          }
        }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
          totalCount
          nodes {
            stargazerCount
            languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node {
                  name
                  color
                }
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "gaurav2025-gv-3d-contrib",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data or not data.get("data", {}).get("user"):
        return None

    user = data["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]

    repos = user["repositories"]["nodes"]
    total_stars = sum(r["stargazerCount"] for r in repos)
    lang_totals: dict[str, dict] = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or "#8b949e"
            if name not in lang_totals:
                lang_totals[name] = {"size": 0, "color": color}
            lang_totals[name]["size"] += edge["size"]

    total_bytes = sum(v["size"] for v in lang_totals.values()) or 1
    top_langs = sorted(
        [
            (k, round(v["size"] * 100 / total_bytes, 1), v["color"])
            for k, v in lang_totals.items()
        ],
        key=lambda x: x[1],
        reverse=True,
    )[:5]

    return {
        "total_contributions": cal["totalContributions"],
        "weeks": weeks,
        "total_repos": user["repositories"]["totalCount"],
        "total_stars": total_stars,
        "top_langs": top_langs,
    }


def fallback_data() -> dict:
    # Local preview matching Gaurav's current ~103 contributions & repo stack
    rng = random.Random(42)
    weeks = []
    active_spots = {
        (2, 0): 3, (2, 2): 2, (2, 3): 4, (2, 5): 7, (2, 6): 4,
        (29, 4): 4, (30, 4): 5, (30, 5): 2, (31, 0): 8, (33, 5): 4,
        (36, 6): 2, (38, 0): 4, (38, 1): 3, (38, 2): 3, (38, 5): 2,
        (39, 4): 3, (39, 6): 2, (40, 5): 3, (40, 6): 2, (44, 3): 5,
        (46, 2): 4, (47, 5): 6, (49, 1): 5, (50, 4): 7, (51, 2): 9, (52, 3): 8,
    }
    for w in range(53):
        days = []
        for d in range(7):
            days.append(active_spots.get((w, d), 0))
        weeks.append(days)

    return {
        "total_contributions": 103,
        "weeks": weeks,
        "total_repos": 16,
        "total_stars": 3,
        "top_langs": [
            ("JavaScript", 38.4, "#f1e05a"),
            ("Go", 29.2, "#00add8"),
            ("Python", 16.8, "#3572A5"),
            ("TypeScript", 9.4, "#3178c6"),
            ("HTML", 6.2, "#e34c26"),
        ],
    }


def lerp_color(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def week_palette(week_idx: int, total_weeks: int) -> tuple[int, int, int]:
    stops = [
        (56, 189, 248),   # Cyan #38bdf8
        (168, 85, 247),   # Purple #a855f7
        (244, 114, 182),  # Pink #f472b6
        (16, 185, 129),   # Emerald #10b981
    ]
    pos = (week_idx / max(total_weeks - 1, 1)) * (len(stops) - 1)
    idx = min(int(pos), len(stops) - 2)
    return lerp_color(stops[idx], stops[idx + 1], pos - idx)


def shade(rgb: tuple[int, int, int], factor: float) -> str:
    r = max(0, min(255, int(rgb[0] * factor)))
    g = max(0, min(255, int(rgb[1] * factor)))
    b = max(0, min(255, int(rgb[2] * factor)))
    return f"rgb({r},{g},{b})"


def iso_bar(cx: float, cy: float, h: float, top_col: str, left_col: str, right_col: str, delay_s: float) -> str:
    top_pts = f"{cx:.1f},{cy - h:.1f} {cx + DX:.1f},{cy + DY - h:.1f} {cx:.1f},{cy + 2 * DY - h:.1f} {cx - DX:.1f},{cy + DY - h:.1f}"
    left_pts = f"{cx - DX:.1f},{cy + DY - h:.1f} {cx:.1f},{cy + 2 * DY - h:.1f} {cx:.1f},{cy + 2 * DY:.1f} {cx - DX:.1f},{cy + DY:.1f}"
    right_pts = f"{cx:.1f},{cy + 2 * DY - h:.1f} {cx + DX:.1f},{cy + DY - h:.1f} {cx + DX:.1f},{cy + DY:.1f} {cx:.1f},{cy + 2 * DY:.1f}"

    if h <= 3.5:
        return (
            f'<polygon points="{top_pts}" fill="{top_col}" stroke="#161b22" stroke-width="0.4"/>'
            f'<polygon points="{left_pts}" fill="{left_col}"/>'
            f'<polygon points="{right_pts}" fill="{right_col}"/>'
        )

    # Subtle rise animation for active pillars
    return (
        f'<g>'
        f'<animateTransform attributeName="transform" type="translate" '
        f'from="0 {min(h * 0.4, 18):.1f}" to="0 0" begin="{delay_s:.2f}s" dur="0.9s" fill="freeze"/>'
        f'<polygon points="{left_pts}" fill="{left_col}"/>'
        f'<polygon points="{right_pts}" fill="{right_col}"/>'
        f'<polygon points="{top_pts}" fill="{top_col}"/>'
        f'</g>'
    )


def build_svg(data: dict) -> str:
    weeks = data["weeks"]
    total_weeks = len(weeks)
    bars_svg: list[str] = []

    for w_idx, days in enumerate(weeks):
        base_rgb = week_palette(w_idx, total_weeks)
        for d_idx, count in enumerate(days):
            cx = ORIGIN_X + (w_idx - d_idx) * DX
            cy = ORIGIN_Y + (w_idx + d_idx) * DY

            if count == 0:
                h = 2.6
                top_c = shade(base_rgb, 0.22)
                left_c = shade(base_rgb, 0.16)
                right_c = shade(base_rgb, 0.12)
            else:
                h = 7.0 + min(count, 14) * 4.2
                boost = min(1.25, 0.85 + count * 0.05)
                top_c = shade(base_rgb, boost)
                left_c = shade(base_rgb, boost * 0.72)
                right_c = shade(base_rgb, boost * 0.52)

            delay_s = (w_idx * 0.015)
            bars_svg.append(iso_bar(cx, cy, h, top_c, left_c, right_c, delay_s))

    # Language stacked bar
    lang_bars = []
    lang_legend = []
    bar_x = 0.0
    bar_total_w = 240.0
    for idx, (name, pct, color) in enumerate(data["top_langs"]):
        seg_w = max(4.0, (pct / 100.0) * bar_total_w)
        lang_bars.append(
            f'<rect x="{bar_x:.1f}" y="0" width="{seg_w:.1f}" height="8" fill="{color}"/>'
        )
        bar_x += seg_w

        ly = 24 + idx * 24
        lang_legend.append(
            f'<g transform="translate(0,{ly})">'
            f'<circle cx="5" cy="5" r="4.5" fill="{color}"/>'
            f'<text x="16" y="9" fill="#e6edf3" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="12.5" font-weight="600">{escape(name)}</text>'
            f'<text x="240" y="9" text-anchor="end" fill="#8b949e" font-family="Consolas,Monaco,monospace" font-size="12">{pct:.1f}%</text>'
            f'</g>'
        )

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#050814"/>
      <stop offset="60%" stop-color="#0d1117"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <linearGradient id="border" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.5"/>
      <stop offset="50%" stop-color="#a855f7" stop-opacity="0.4"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0.5"/>
    </linearGradient>
    <radialGradient id="glow" cx="38%" cy="55%" r="50%">
      <stop offset="0%" stop-color="#a855f7" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#a855f7" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="barClip">
      <rect x="0" y="0" width="240" height="8" rx="4"/>
    </clipPath>
  </defs>

  <rect width="{WIDTH}" height="{HEIGHT}" rx="18" fill="url(#bg)"/>
  <rect width="{WIDTH}" height="{HEIGHT}" rx="18" fill="url(#glow)"/>

  <!-- Header -->
  <text x="32" y="42" fill="#e6edf3" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="18" font-weight="700">
    3D Contribution Skyline
  </text>
  <text x="32" y="62" fill="#8b949e" font-family="Consolas,Monaco,monospace" font-size="12">
    @{escape(USERNAME)}  •  Updated {now_str}
  </text>

  <!-- 3D Isometric Bars -->
  <g>
    {"".join(bars_svg)}
  </g>

  <!-- Right Telemetry Panel -->
  <g transform="translate(700, 32)">
    <rect width="272" height="396" rx="14" fill="#0d1117" fill-opacity="0.82" stroke="#30363d" stroke-width="1"/>

    <text x="18" y="30" fill="#38bdf8" font-family="Consolas,Monaco,monospace" font-size="11.5" font-weight="700" letter-spacing="1">
      LIVE GITHUB TELEMETRY
    </text>

    <!-- Stat Row 1 -->
    <g transform="translate(16, 48)">
      <rect width="240" height="58" rx="10" fill="#161b22" stroke="#30363d" stroke-width="1"/>
      <text x="14" y="23" fill="#8b949e" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="11.5">Total Contributions (1Y)</text>
      <text x="14" y="46" fill="#facc15" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="22" font-weight="800">{data["total_contributions"]}</text>
      <circle cx="218" cy="29" r="5" fill="#10b981">
        <animate attributeName="opacity" values="1;0.3;1" dur="2s" repeatCount="indefinite"/>
      </circle>
    </g>

    <!-- Stat Row 2 (Repos & Stars) -->
    <g transform="translate(16, 118)">
      <rect width="114" height="58" rx="10" fill="#161b22" stroke="#30363d" stroke-width="1"/>
      <text x="12" y="22" fill="#8b949e" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="11.5">Repositories</text>
      <text x="12" y="45" fill="#38bdf8" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="20" font-weight="800">{data["total_repos"]}</text>

      <rect x="126" width="114" height="58" rx="10" fill="#161b22" stroke="#30363d" stroke-width="1"/>
      <text x="138" y="22" fill="#8b949e" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="11.5">Total Stars</text>
      <text x="138" y="45" fill="#a855f7" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="20" font-weight="800">{data["total_stars"]}</text>
    </g>

    <!-- Top Languages -->
    <g transform="translate(16, 198)">
      <text x="0" y="0" fill="#e6edf3" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="13.5" font-weight="700">Top Languages</text>
      <g transform="translate(0, 12)" clip-path="url(#barClip)">
        {"".join(lang_bars)}
      </g>
      <g transform="translate(0, 18)">
        {"".join(lang_legend)}
      </g>
    </g>
  </g>

  <rect x="0.75" y="0.75" width="{WIDTH - 1.5}" height="{HEIGHT - 1.5}" rx="18" fill="none" stroke="url(#border)" stroke-width="1.5"/>
</svg>
"""


def main() -> None:
    data = fetch_live_github_data(USERNAME, TOKEN)
    mode = "LIVE GitHub API" if data else "Local Preview"
    if data is None:
        data = fallback_data()

    out = Path(__file__).parent / "contrib-3d.svg"
    out.write_text(build_svg(data), encoding="utf-8")
    print(f"Generated {out} ({mode})")


if __name__ == "__main__":
    main()
