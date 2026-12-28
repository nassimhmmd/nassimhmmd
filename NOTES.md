# Lap of the year — how it works

A motorcycle rides a GitHub contribution year. Days rest in GitHub's own
green; as the bike reaches each one it is struck, derezzes, and rebuilds in
cyan, which holds behind it until the lap resets.

## Files

| file | what it is |
|---|---|
| `README.md` | the profile page itself: the `<picture>` block |
| `tour.py` | the generator; writes `tour-dark.svg` and `tour-light.svg` |
| `tour-dark.svg`, `tour-light.svg` | the output, one per theme |
| `simulate.py` | renders synthetic years at 20/40/50/60/80% activity |
| `tsim-*.svg` | those simulations, to check it still works when busier |
| `.github/workflows/tour.yml` | re-renders daily on GitHub |
| `.gitignore` | keeps the preview-only SVGs out of the repo |

Regenerate: `python3 tour.py .` and `python3 simulate.py .`

To look at any of them, open the `.svg` in a browser: CSS and SMIL both
play when the file is opened directly, and reloading the tab restarts the
lap. `tsim-*.svg` is gitignored - the simulations are for judging the
design locally, and only `tour-dark.svg` and `tour-light.svg` are ever
served.

## Knobs

At the top of `tour.py`: `SPEED` (px/sec), `TRAIL` (ribbon length, thousandths
of a lap), `MIN_DUR`/`MAX_DUR` (lap seconds). Colours live in `THEMES`:
`base` is GitHub's own green scale, `tron` what a day converts to, `flare`
the instant it is struck.

## How it works

**Routing is orthogonal.** Horizontal and vertical runs only, no curves and no
diagonals, because light cycles turn at right angles and nothing else. Each
leg is an L, longer axis first, so the corner lands near the destination and
reads as a trace turning into a pad. Every segment being axis-aligned also
makes arrival times exact: a segment's length is a single delta rather than a
sampled arc.

**Derez.** On arrival a block flashes, punches up, collapses to nothing and
rebuilds in cyan. About 1.35s, ~6% of the lap. Blocks always come
back: a day that stayed gone would leave the graph emptier than the year
really was, and anyone arriving mid-lap would read it as fewer contributions.

**The flash is always the luminance extreme** — near-white on dark, near-black
on light. On a light panel a bright flash cannot register, so the two themes
are mirrors rather than one being a washed-out copy.

**Scaling uses `transform-box: fill-box`.** Without it an SVG element's
`transform-origin` resolves against the view-box, so blocks collapse toward
the centre of the image instead of their own. Note `rsvg-convert` honours
neither property, so it cannot verify this; use a real browser.

**The resting state is a plain contribution graph.** Every day carries a real
`fill` attribute in GitHub's own palette, so with CSS animation stripped the
graph is still correct and readable. The animation is purely additive.

## Self-check

`validate()` runs before any file is written and refuses to publish an SVG
whose elements reference an animation the stylesheet never defines. That
failure is silent — the browser skips the animation, the dash keeps its
initial offset, and the trail sits off the start of the path, invisible —
and a static render looks fine either way.

## Deployment

See `DEPLOY.md`.
