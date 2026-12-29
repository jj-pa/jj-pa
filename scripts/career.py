"""Draws the career calendar: one slip per month, from the first job to today."""

import json
import random
import sys
from datetime import date, datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
GLYPHS = json.loads((ROOT / "scripts/glyphs.json").read_text(encoding="utf-8"))

# Company, logo in scripts/logos and first month, oldest first. Each job ends when the next one starts.
JOBS = [
    ("Hansol PNS", "hansol-pns", 2019, 1),
    ("Jobis&Villains", "jobis-villains", 2022, 4),
    ("APR", "apr", 2026, 1),
]
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
THEMES = {
    "": {"text": "#1f2328", "muted": "#59636e", "empty": "#eceef6", "edge": "#d1d9e0", "line": "#d1d9e0", "from": "#bcc3f2", "mid": "#6f7bdc", "to": "#2b35a0"},
    "-dark": {"text": "#f0f6fc", "muted": "#9198a1", "empty": "#1a1f2c", "edge": "#ffffff", "line": "#3d444d", "from": "#4a55b8", "mid": "#7f8af0", "to": "#c3c9ff"},
}
WIDTH = 392
LEFT, TOP = 38, 40
STEP_X, STEP_Y = 17, 15
# Labels sit on the row of the first year, but never further apart than this.
LABEL_ROWS = 3
SLIP = "M0 0H10.5L14 3.5V11H0Z"
STYLE = (
    ".s{transform-origin:7px 5.5px;animation:s .9s cubic-bezier(.2,.8,.2,1) both}"
    "@keyframes s{from{transform:translate(var(--x),var(--y)) rotate(var(--r))}}"
    ".l{animation:l .5s 1.5s both}@keyframes l{from{opacity:0}}"
    "@media(prefers-reduced-motion:reduce){.s,.l{animation:none}}"
)


def text(x, y, value, fill, size, weight="regular", css="l", right=False):
    scale = size / 100
    glyphs = [GLYPHS[weight][char] for char in value]
    if right:
        x -= sum(width for width, _ in glyphs) * scale
    parts, offset = [], 0
    for width, path in glyphs:
        if path:
            parts.append(f'<path transform="translate({offset:.1f})" d="{path}"/>')
        offset += width
    return f'<g class="{css}" fill="{fill}" transform="translate({x:.2f} {y:.2f}) scale({scale:g})">{"".join(parts)}</g>'


def logo(x, y, name, edge):
    """The white tile keeps the original logo colours readable in the dark theme."""
    art = (ROOT / f"scripts/logos/{name}.svg").read_text(encoding="utf-8").strip()
    placed = art.replace("<svg ", f'<svg x="{x}" y="{y}" width="26" height="26" ', 1)
    return f'<g class="l"><rect x="{x + 0.5}" y="{y + 0.5}" width="25" height="25" rx="6" fill="#fff" stroke="{edge}"/>{placed}</g>'


def shade(theme, index):
    """Older jobs are lighter, the current one is the strongest."""
    position = index / (len(JOBS) - 1) * 2
    start, end = (theme["from"], theme["mid"]) if position <= 1 else (theme["mid"], theme["to"])
    ratio = position if position <= 1 else position - 1
    channels = [(int(start[i : i + 2], 16), int(end[i : i + 2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(a + (b - a) * ratio):02x}" for a, b in channels)


def periods():
    for index, (name, image, year, month) in enumerate(JOBS):
        end = "Present"
        if index + 1 < len(JOBS):
            _, _, end_year, end_month = JOBS[index + 1]
            end = f"{MONTHS[end_month - 1]} {end_year}"
        yield name, image, year, f"{MONTHS[month - 1]} {year} – {end}"


def draw(theme, today):
    first_year = JOBS[0][2]
    years = today.year - first_year + 1
    months = (today.year - first_year) * 12 + today.month
    starts = [(year - first_year) * 12 + month - 1 for _, _, year, month in JOBS]
    height = TOP + years * STEP_Y + 16
    label = "; ".join(f"{name}, {period}" for name, _, _, period in periods())

    body = [text(0, 14, "Career", theme["text"], 16, "bold", css="")]
    body.append(text(LEFT, 32, "Jan", theme["muted"], 11))
    body.append(text(LEFT + 12 * STEP_X - 3, 32, "Dec", theme["muted"], 11, right=True))
    for row in range(years):
        body.append(text(0, TOP + row * STEP_Y + 9.5, str(first_year + row), theme["muted"], 11.5))
    for month in range(starts[0], years * 12):
        x, y = LEFT + month % 12 * STEP_X, TOP + month // 12 * STEP_Y
        if month >= months:
            body.append(f'<path class="l" transform="translate({x} {y})" fill="{theme["empty"]}" d="{SLIP}"/>')
            continue
        job = max(index for index, start in enumerate(starts) if start <= month)
        scatter = random.Random(month)
        dx = scatter.uniform(4, WIDTH - 24) - x
        dy = scatter.uniform(26, height - 16) - y
        turn = scatter.uniform(-70, 70)
        delay = 0.35 + 1.05 * month / months
        body.append(
            f'<g transform="translate({x} {y})"><path class="s" fill="{shade(theme, job)}" d="{SLIP}" '
            f'style="--x:{dx:.0f}px;--y:{dy:.0f}px;--r:{turn:.0f}deg;animation-delay:{delay:.2f}s"/></g>'
        )
    row = 0
    for name, image, year, period in periods():
        row = min(year - first_year, row + LABEL_ROWS)
        x, y = LEFT + 12 * STEP_X + 13, TOP + row * STEP_Y + 10
        body.append(logo(x, y - 10, image, theme["edge"]))
        body.append(text(x + 33, y, name, theme["text"], 13, "bold"))
        body.append(text(x + 33, y + 14.5, period, theme["muted"], 11.5))

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img">'
        f'<title>Career: {escape(label)}</title><style>{STYLE}</style>{"".join(body)}</svg>\n'
    )


def divider(theme, today):
    """Separates Career from Tech, as tall as the calendar."""
    height = TOP + (today.year - JOBS[0][2] + 1) * STEP_Y
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="29" height="{height}" viewBox="0 0 29 {height}">'
        f'<path fill="{theme["line"]}" d="M15 2h1V{height}h-1Z"/></svg>\n'
    )


if __name__ == "__main__":
    today = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.now(ZoneInfo("Asia/Seoul")).date()
    for suffix, theme in THEMES.items():
        (ROOT / f"images/career{suffix}.svg").write_text(draw(theme, today), encoding="utf-8")
        (ROOT / f"images/divider{suffix}.svg").write_text(divider(theme, today), encoding="utf-8")
