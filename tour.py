#!/usr/bin/env python3
"""
Lap of the year: a bike rides a GitHub contribution graph in date order.

Every active day is a waypoint. Days rest in GitHub's own green and
convert as the bike reaches them, holding until the lap resets. The route
only turns at right angles. Pure SVG, CSS and SMIL; no JavaScript.
"""
import json
import subprocess
import os
import sys

CELL, GAP = 11, 3
PITCH = CELL + GAP
WEEKS, DAYS = 53, 7
PAD_L, PAD_R, PAD_T, PAD_B = 20, 20, 26, 36
GRID_W = WEEKS * PITCH - GAP
GRID_H = DAYS * PITCH - GAP
W = PAD_L + GRID_W + PAD_R
H = PAD_T + GRID_H + PAD_B
SPEED = 115.0        # px/sec
TRAIL = 24           # trail length, in thousandths of the lap
MIN_DUR, MAX_DUR = 14.0, 30.0
THEMES = {
    "dark": dict(
        bg="#0b0d12", panel="#101319", frame="#1d222c",
        empty="#161b22",                      # GitHub's own empty cell
        # full brightness at rest, so the graph reads with no animation
        base=["", "#0e4429", "#006d32", "#26a641", "#39d353"],  # GitHub's own scale
        # what a day converts to; cyan stays legible under red-green
        # colour blindness, where green reads grey-brown and cyan blue
        tron=["", "#12606c", "#1288a0", "#17b8d4", "#38ecff"],
        # the strike: always the luminance extreme of the sequence
        flare="#eaffff",
        road="#1a1e26", road_lit="#00d8ef",
        trail_hot="#7af0ff", trail_core="#eaffff",
        bike="#0a0a0c", accent="#c62828", accent_hi="#ff6b5e",
        text="#6e7681", text_hi="#adbac7",
    ),
    "light": dict(
        bg="#ffffff", panel="#f5f7fa", frame="#dde3ea",
        empty="#ebedf0",                      # GitHub's own empty cell
        base=["", "#9be9a8", "#40c463", "#30a14e", "#216e39"],  # GitHub's own scale
        tron=["", "#86d2de", "#3fa8bd", "#167d95", "#0b5366"],
        flare="#02181e",                      # dark: a bright flash cannot
                                              # register on a light panel
        road="#dfe5ec", road_lit="#0696ad",
        trail_hot="#23b6cc", trail_core="#063a47",
        bike="#1b1f24", accent="#c62828", accent_hi="#e04a3f",
        text="#8b949e", text_hi="#424a53",
    ),
}


def validate(svg):
    """
    Fail loudly if the stylesheet and the elements disagree.

    Every animation that an element asks for must actually be defined.
    A missing @keyframes does not error anywhere: the browser just skips
    the animation, the dash keeps its initial offset, and the trail sits
    off the start of the path, invisible. Static renders look fine, so
    nothing catches it except a check like this one.
    """
    import re
    KEYWORDS = {"none", "inherit", "initial", "unset", "revert"}
    refs = set(re.findall(r'animation:([A-Za-z][\w-]*)', svg)) - KEYWORDS
    defs = set(re.findall(r'@keyframes ([A-Za-z][\w-]*)\s*\{', svg))
    missing = refs - defs
    if missing:
        raise SystemExit(
            "BROKEN: animations referenced but never defined: "
            + ", ".join(sorted(missing)))

    # a class with no CSS rule is usually fine, so this only warns
    used = set(re.findall(r'class="([^"]+)"', svg))
    used = {c for group in used for c in group.split()}
    styled = set(re.findall(r'\.([A-Za-z][\w-]*)\s*\{', svg))
    orphan = {c for c in used if c not in styled} - {"rider"}
    if orphan:
        print("  note: classes with no CSS rule: " + ", ".join(sorted(orphan)))
    return len(refs)


def whoami():
    """
    Whose contributions to draw.

    Nothing is hardcoded, so a fork renders the forker's own year. In
    Actions the repository owner is already in the environment; locally
    it is whoever gh is authenticated as. GITHUB_USER overrides both.
    """
    for name in ("GITHUB_USER", "GITHUB_REPOSITORY_OWNER"):
        if os.environ.get(name):
            return os.environ[name]
    out = subprocess.run(["gh", "api", "user", "--jq", ".login"],
                         capture_output=True, text=True)
    if out.returncode == 0 and out.stdout.strip():
        return out.stdout.strip()
    sys.exit("Cannot tell which account to draw: set GITHUB_USER, "
             "or authenticate with `gh auth login`.")


def fetch():
    q = ('{user(login:"%s"){contributionsCollection{contributionCalendar'
         '{totalContributions weeks{contributionDays'
         '{contributionCount date weekday}}}}}}' % whoami())
    out = subprocess.run(["gh", "api", "graphql", "-f", "query=" + q],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def level(c, mx):
    if c <= 0:
        return 0
    if mx <= 4:
        return min(4, c)
    q = c / mx
    return 1 if q <= .25 else 2 if q <= .5 else 3 if q <= .75 else 4


def centre(wi, di):
    return (PAD_L + wi * PITCH + CELL / 2.0,
            PAD_T + di * PITCH + CELL / 2.0)

# ------------------------------------------------------------ the route
def trail_layers(path, full_len, trail_px, t, dur):
    """
    A light-ribbon that fades behind the bike.
    One stroke cannot vary its opacity along its own length, so the
    falloff is built by stacking: every layer's dash ends exactly on the
    bike, but each reaches further back. Near the bike all of them
    overlap and the colour piles up; at the tail only the longest
    remains. A wide dim pass underneath gives the bloom, a short
    white-hot pass on top gives the core.
    """
    body, css = [], []
    def layer(idx, length, width, colour, opacity, cap="round"):
        length = max(6.0, length)
        body.append(
            f'<path class="tl{idx}" d="{path}" fill="none" stroke="{colour}" '
            f'stroke-width="{width}" stroke-linecap="{cap}" stroke-linejoin="miter" stroke-miterlimit="4" '
            f'opacity="{opacity}" stroke-dasharray="{length:.1f} {full_len:.1f}" '
            f'stroke-dashoffset="{length:.1f}"/>')
        css.append(
            f'.tl{idx}{{stroke-dasharray:{length:.1f} {full_len:.1f};'
            f'animation:ch{idx} {dur:.1f}s linear infinite}}'
            f'@keyframes ch{idx}'
            f'{{from{{stroke-dashoffset:{length:.1f}}}'
            f'to{{stroke-dashoffset:{length-full_len:.1f}}}}}')

    # bloom
    layer(0, trail_px * 1.15, 9.0, t["road_lit"], 0.10)
    layer(1, trail_px * 1.00, 5.5, t["road_lit"], 0.16)

    # body: four passes, each shorter than the last, stacking toward the bike
    N = 4
    for k in range(N):
        layer(2 + k, trail_px * (k + 1) / N, 2.6, t["trail_hot"], 0.26)

    # core
    layer(2 + N, trail_px * 0.30, 1.3, t["trail_core"], 0.92)
    return body, css


def ortho_path(pts):
    """Axis-aligned polyline as H/V commands."""
    d = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    px, py = pts[0]
    for (x, y) in pts[1:]:
        if abs(y - py) < 0.05 and abs(x - px) >= 0.05:
            d.append(f"H {x:.1f}")
        elif abs(x - px) < 0.05 and abs(y - py) >= 0.05:
            d.append(f"V {y:.1f}")
        elif abs(x - px) >= 0.05 or abs(y - py) >= 0.05:
            d.append(f"L {x:.1f} {y:.1f}")     # should not happen
        px, py = x, y
    return " ".join(d)


def manhattan_route(way):
    """
    Route through every waypoint using only horizontal and vertical runs.

    Light cycles turn at right angles and nothing else, so each leg is an
    L: the longer axis first, then the shorter. Leading with the long run
    keeps the corner near the destination, which reads as a trace turning
    into a pad rather than as a staircase.

    Returns the polyline and, for each waypoint, its index in it.
    """
    pts = [way[0]]
    widx = [0]
    for (x1, y1) in way[1:]:
        x0, y0 = pts[-1]
        if abs(x1 - x0) >= abs(y1 - y0):
            corner = (x1, y0)                   # across, then down
        else:
            corner = (x0, y1)                   # down, then across
        if corner != (x0, y0):
            pts.append(corner)
        if (x1, y1) != pts[-1]:
            pts.append((x1, y1))
        widx.append(len(pts) - 1)
    return pts, widx


def close_loop(pts, first):
    """Return to the start below the grid, still only turning at 90 degrees."""
    y = PAD_T + GRID_H + 13
    x0, _ = pts[-1]
    pts = pts + [(x0, y), (first[0], y), (first[0], first[1])]
    return pts


def ortho_arrivals(pts, widx):
    """
    Fraction of the lap at which the bike reaches each waypoint.
    Every segment is axis-aligned, so its length is just the one delta.
    """
    cum, run = [0.0], 0.0
    for i in range(1, len(pts)):
        run += abs(pts[i][0] - pts[i-1][0]) + abs(pts[i][1] - pts[i-1][1])
        cum.append(run)
    total = run
    return [cum[i] / total for i in widx], total


# ----------------------------------------------------------- bike sprite
def bike_topdown(t):
    return f'''
      <g class="lean">
        <ellipse cx="0" cy="0" rx="15" ry="7.5" fill="url(#underglow)"/>
        <path d="M 10 -2.6 L 42 -12 L 42 12 L 10 2.6 Z" fill="url(#beam)"/>
        <rect x="-10" y="-2.5" width="7" height="5" rx="1.3" fill="{t['bike']}"/>
        <rect x="6" y="-2.2" width="6" height="4.4" rx="1.2" fill="{t['bike']}"/>
        <path d="M -9 -3 L -2.5 -4 L -2.5 4 L -9 3 Z" fill="{t['accent']}"/>
        <path d="M -3.5 -4.4 C 2 -5, 6.5 -4, 10 -2.3
                 L 10 2.3 C 6.5 4, 2 5, -3.5 4.4 Z" fill="{t['accent']}"/>
        <path d="M -1.5 -3.8 C 3 -4.2, 6.5 -3.4, 9.5 -2
                 L 9.5 -0.7 C 5.5 -2.3, 1.5 -3, -1.5 -2.7 Z"
              fill="{t['accent_hi']}" opacity="0.5"/>
        <path d="M 3.5 -4.4 L 6 -6 M 3.5 4.4 L 6 6"
              stroke="{t['bike']}" stroke-width="1.4" stroke-linecap="round"/>

        <!-- circuit lines: the bodywork stays the bike's own red, the
             glowing parts take the circuit colour, so the ribbon reads as
             coming from the machine rather than trailing behind it -->
        <path d="M -8.6 -3.4 C -2 -4.6, 4 -4.1, 9.4 -2.2"
              stroke="{t['road_lit']}" stroke-width="0.85" fill="none"
              stroke-linecap="round" opacity="0.95"/>
        <path d="M -8.6 3.4 C -2 4.6, 4 4.1, 9.4 2.2"
              stroke="{t['road_lit']}" stroke-width="0.85" fill="none"
              stroke-linecap="round" opacity="0.95"/>
        <path d="M -3.0 -4.3 L -3.0 4.3" stroke="{t['road_lit']}"
              stroke-width="0.8" stroke-linecap="round" opacity="0.8"/>
        <rect x="-5" y="-3.9" width="7.6" height="7.8" rx="3.2" fill="{t['bike']}"/>
        <circle cx="0.3" cy="0" r="2.9" fill="{t['bike']}"/>
        <circle cx="1.3" cy="0" r="1.7" fill="{t['accent_hi']}" opacity="0.28"/>
        <circle cx="10.1" cy="0" r="1.6" fill="{t['trail_core']}"/>
        <circle cx="-9.4" cy="0" r="1.1" fill="{t['road_lit']}" opacity="0.95"/>
      </g>'''

# ------------------------------------------------------------------ svg
def build(cal, theme):
    t = THEMES[theme]
    weeks = cal["weeks"]
    total = cal["totalContributions"]
    counts = [d["contributionCount"] for w in weeks for d in w["contributionDays"]]
    mx = max(counts) if counts else 0
    days = []
    for wi, wk in enumerate(weeks):
        for day in wk["contributionDays"]:
            lv = level(day["contributionCount"], mx)
            days.append((wi, day["weekday"], lv))

    # Read alternate weeks bottom-up. Strict date order would sawtooth:
    # down a column, then a long jump back to the top of the next.
    by_week = {}
    for wi, di, lv in days:
        if lv:
            by_week.setdefault(wi, []).append((wi, di, lv))
    active = []
    for wi in sorted(by_week):
        col = sorted(by_week[wi], key=lambda a: a[1], reverse=bool(wi % 2))
        active.extend(col)
    if len(active) < 2:
        active = [(0, 3, 1), (WEEKS - 1, 3, 1)]

    # anchor at the first and last week so the bike rides the whole year
    start = centre(0, 3)
    end = centre(WEEKS - 1, 3)
    way = [start] + [centre(wi, di) for wi, di, _ in active] + [end]
    pts, widx = manhattan_route(way)
    pts = close_loop(pts, way[0])
    arr_all, full_len = ortho_arrivals(pts, widx)
    arr = arr_all[1:-1]
    dur = max(MIN_DUR, min(MAX_DUR, full_len / SPEED))
    path = ortho_path(pts) + " Z"
    trail_px = max(26.0, full_len * TRAIL / 1000.0)
    p = [f'''<defs>
    <linearGradient id="beam" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['trail_core']}" stop-opacity="{0.20 if theme=='dark' else 0.11}"/>
      <stop offset="100%" stop-color="{t['trail_core']}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="underglow">
      <stop offset="0%" stop-color="{t['road_lit']}" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="{t['road_lit']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="spark">
      <stop offset="0%" stop-color="{t['road_lit']}" stop-opacity="0.65"/>
      <stop offset="55%" stop-color="{t['road_lit']}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="{t['road_lit']}" stop-opacity="0"/>
    </radialGradient>
  </defs>''']
    p.append(f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>')
    p.append(f'<rect x="{PAD_L-8}" y="{PAD_T-8}" width="{GRID_W+16}" '
             f'height="{GRID_H+16}" rx="9" fill="{t["panel"]}" '
             f'stroke="{t["frame"]}" stroke-width="1"/>')

    # every day is drawn, so the graph stays readable as a graph
    quiet = "".join(
        f'<rect x="{PAD_L+wi*PITCH}" y="{PAD_T+di*PITCH}" width="{CELL}" '
        f'height="{CELL}" rx="2.5" fill="{t["empty"]}"/>'
        for wi, di, lv in days if not lv)
    p.append(f"<g>{quiet}</g>")

    # A short trail chasing the bike, with no permanent road: a line
    # joining every day reads as structure that is not really there.
    # TRAIL is a share of the lap, so it scales with route length.
    tl_body, tl_css = trail_layers(path, full_len, trail_px, t, dur)
    p.append("<g>" + "".join(tl_body) + "</g>")

    # active days: resting colour until reached, converted after
    buckets = {}
    cells, sparks = [], []
    for (wi, di, lv), f in zip(active, arr):
        b = round(f * 400) / 400.0          # share keyframes between near-identical times
        buckets.setdefault((b, lv), True)
        cls = f"v{int(b*400)}l{lv}"

        # A real fill attribute, not just a class: a renderer that ignores
        # CSS animation would otherwise paint these with the default fill.
        cells.append(f'<rect x="{PAD_L+wi*PITCH}" y="{PAD_T+di*PITCH}" '
                     f'width="{CELL}" height="{CELL}" rx="2.5" '
                     f'fill="{t["base"][lv]}" class="{cls}"/>')
        sparks.append(f'<circle cx="{PAD_L+wi*PITCH+CELL/2:.1f}" '
                      f'cy="{PAD_T+di*PITCH+CELL/2:.1f}" r="14" '
                      f'fill="url(#spark)" class="s{int(b*400)}"/>')
    p.append(f"<g>{''.join(sparks)}</g>")
    p.append(f"<g>{''.join(cells)}</g>")
    # The bike rides with CSS, not SMIL animateMotion. SMIL keeps its own
    # timeline, so anything that restarts one clock and not the other - a
    # back-navigation restoring the page from cache, say - leaves the bike
    # running ahead of its own trail until the next reload. One clock for
    # everything makes that impossible rather than merely unlikely.
    p.append(f'<g class="rider">{bike_topdown(t)}</g>')
    p.append(f'<text x="{PAD_L}" y="{H-9}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" '
             f'font-size="9" fill="{t["text"]}">'
             f'<tspan fill="{t["text_hi"]}">{total}</tspan> contributions '
             f'· {len(active)} days ridden</text>')
    p.append(f'<text x="{W-PAD_R}" y="{H-9}" text-anchor="end" '
             f'font-family="ui-monospace,SFMono-Regular,Menlo,monospace" '
             f'font-size="9" fill="{t["text"]}">one lap · {dur:.0f}s</text>')

    # Per-arrival keyframes: struck, collapsed, rebuilt in the new colour.
    # Blocks always return to full size, or the graph would empty out over
    # a lap. Colour and transform share one rule, so this costs no extra CSS.
    def at(seconds):
        """A moment after arrival, as a percentage of the lap."""
        return min(100.0, pc + seconds / dur * 100.0)

    kf = []
    for (b, lv) in buckets:
        pc = b * 100.0
        name = f"v{int(b*400)}l{lv}"
        a = max(0.0, pc - 0.4)
        kf.append(
            f"@keyframes k{name}{{"
            f"0%,{a:.2f}%{{fill:{t['base'][lv]};transform:scale(1)}}"
            f"{pc:.2f}%{{fill:{t['flare']};transform:scale(1.34)}}"
            f"{at(0.10):.2f}%{{fill:{t['flare']};transform:scale(1.18)}}"
            f"{at(0.34):.2f}%{{fill:{t['flare']};transform:scale(0.06)}}"
            f"{at(0.78):.2f}%{{fill:{t['tron'][lv]};transform:scale(0.72)}}"
            f"{at(1.05):.2f}%{{fill:{t['tron'][lv]};transform:scale(1.10)}}"
            f"{at(1.35):.2f}%{{fill:{t['tron'][lv]};transform:scale(1)}}"
            f"100%{{fill:{t['tron'][lv]};transform:scale(1)}}}}")
        # transform-box: without it an SVG element's transform-origin is
        # resolved against the view-box, so every block would collapse
        # toward the centre of the whole image instead of its own.
        kf.append(f".{name}{{transform-box:fill-box;transform-origin:50% 50%;"
                  f"animation:k{name} {dur:.1f}s linear infinite}}")
    for (b, lv) in {(b, 0) for (b, lv) in buckets}:
        pc = b * 100.0
        kf.append(
            f"@keyframes s{int(b*400)}k{{0%,{max(0.0,pc-0.4):.2f}%{{opacity:0}}"
            f"{pc:.2f}%{{opacity:1}}"
            f"{min(100.0,pc+4.0):.2f}%{{opacity:0}}100%{{opacity:0}}}}")
        kf.append(f".s{int(b*400)}{{opacity:0;"
                  f"animation:s{int(b*400)}k {dur:.1f}s linear infinite}}")
    css = (f'<style>\n' + "\n".join(tl_css) + '\n'
           f'.rider{{offset-path:path("{path}");offset-rotate:auto;'
           f'offset-anchor:0 0;animation:ride {dur:.1f}s linear infinite}}\n'
           f'@keyframes ride{{from{{offset-distance:0%}}'
           f'to{{offset-distance:100%}}}}\n'
           f'.lean{{animation:lean 2.3s ease-in-out infinite;transform-origin:0 0}}\n'
           f'@keyframes lean{{0%,100%{{transform:scaleY(1)}}'
           f'30%{{transform:scaleY(0.9)}}70%{{transform:scaleY(1.07)}}}}\n'
           + "\n".join(kf) +
           f'\n@media (prefers-reduced-motion:reduce){{'
           f'*{{animation:none!important}}}}\n</style>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
           f'viewBox="0 0 {W} {H}" role="img" aria-label="A motorcycle riding '
           f'through {total} contributions in date order, lighting each day as '
           f'it passes">' + css + "".join(p) + '</svg>')
    return svg, dict(days=len(active), dur=dur, length=full_len, total=total)


if __name__ == "__main__":
    cal = fetch()
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for name in ("dark", "light"):
        svg, st = build(cal, name)
        n_anim = validate(svg)          # refuse to write a broken file
        with open(f"{out}/tour-{name}.svg", "w") as f:
            f.write(svg)
        print(f"tour-{name}.svg  {len(svg)/1024:5.1f} KB  "
              f"{st['days']} days  {st['length']:.0f}px  lap {st['dur']:.0f}s  "
              f"{n_anim} animations OK")