#!/usr/bin/env python3
"""
Render the "epic / futuristic / space" variant of the palette wallpapers.

Same idea as render_wallpapers.py - generated here so no stock photo licence is
involved - but the composition is a sci-fi scene instead of a soft gradient:

  * deep-space gradient with nebula clouds in the palette accent
  * starfield with diffraction spikes on the brightest stars
  * perspective wireframe horizon (the "grid floor" every HUD shot uses)
  * orbital ring arcs and a few HUD tick marks / concentric gauges
  * volumetric light columns rising off the horizon
  * vignette + film grain so it sits behind UI text instead of fighting it

Everything is drawn dark: the light theme lays a white veil over it, so a light
sheet still needs the image to be dark on average.

Run:  python3 render_futuristic.py            # writes assets/epic-*.jpg
      python3 render_futuristic.py --only blue red
"""

import argparse
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_W, OUT_H = 2400, 1350
SS = 2              # supersample factor for the line work
QUALITY = 80
SEED = 7

# accent (bright), deep tone, secondary hue for contrast in the nebula
PALETTES = {
    "blue": dict(accent=(96, 165, 250), deep=(10, 26, 58), neb=(37, 99, 235), alt=(56, 189, 248)),
    "green": dict(accent=(163, 230, 53), deep=(12, 30, 10), neb=(101, 163, 13), alt=(34, 197, 94)),
    "red": dict(accent=(248, 113, 113), deep=(38, 10, 10), neb=(220, 38, 38), alt=(251, 146, 60)),
    "purple": dict(accent=(192, 132, 252), deep=(20, 10, 44), neb=(147, 51, 234), alt=(99, 102, 241)),
    "orange": dict(accent=(253, 186, 116), deep=(40, 18, 6), neb=(249, 115, 22), alt=(244, 63, 94)),
    # graphite needs a cold light to avoid reading as flat grey: steel nebula +
    # cyan instruments is the classic "space station" pairing
    "space": dict(accent=(125, 211, 252), deep=(11, 14, 19), neb=(71, 85, 105), alt=(56, 189, 248)),
    "pink": dict(accent=(249, 168, 212), deep=(40, 10, 28), neb=(236, 72, 153), alt=(192, 132, 252)),
    "yellow": dict(accent=(251, 191, 36), deep=(34, 24, 8), neb=(245, 158, 11), alt=(253, 224, 71)),
}



# Two intensities of the same scene:
#   calm - what a data-heavy dashboard needs: horizon pushed down, grid and
#          stars dim, no HUD gauge, blacks deep enough that cards read cleanly
#   hero - the loud version: horizon higher, brighter grid, gauge, stronger
#          blooms. Great as a login/splash backdrop, busy behind tables.
PRESETS = {
    "calm": dict(horizon=0.74, grid_gain=0.34, star_gain=0.42, stars=420, gauge=False,
                 nebula=0.7, beams=0.45, glow=0.40, black=0.72, flare=3),
    "hero": dict(horizon=0.63, grid_gain=1.0, star_gain=1.0, stars=1100, gauge=True,
                 nebula=1.0, beams=1.0, glow=1.0, black=1.0, flare=9),
}
P = dict(PRESETS["calm"])

# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def mesh(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x, y


def blob(x, y, cx, cy, sx, sy, angle=0.0):
    """Rotated gaussian, peak 1.0."""
    dx = x - cx
    dy = y - cy
    if angle:
        ca, sa = math.cos(angle), math.sin(angle)
        dx, dy = dx * ca + dy * sa, -dx * sa + dy * ca
    return np.exp(-(dx * dx / (2 * sx * sx) + dy * dy / (2 * sy * sy)))


def add_glow(acc, mask, rgb, strength):
    """Additive add of a 0..255 mask coloured by rgb."""
    a = (mask.astype(np.float32) / 255.0)[..., None] * strength
    acc += a * np.array(rgb, dtype=np.float32)[None, None, :]


def line_layer(w, h, draw_fn, blur):
    img = Image.new("L", (w * SS, h * SS), 0)
    draw_fn(ImageDraw.Draw(img), SS)
    img = img.resize((w, h), Image.LANCZOS)
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    return img


# --------------------------------------------------------------------------- #
# layers
# --------------------------------------------------------------------------- #
def sky(rng, pal):
    """Deep-space gradient + nebula clouds."""
    w, h = OUT_W, OUT_H
    x, y = mesh(w, h)
    yn = y / (h - 1)

    deep = np.array(pal["deep"], dtype=np.float32) * P["black"]
    top = deep * 0.32
    acc = top[None, None, :] + (deep - top)[None, None, :] * (yn ** 1.6)[..., None]

    # horizon glow: the palette lights the lower third from behind
    acc += (blob(x, y, w * 0.5, h * 1.02, w * 0.85, h * 0.42) * 0.55 * P["glow"])[..., None] * (
        np.array(pal["neb"], dtype=np.float32) * 0.55
    )

    # nebula wisps
    for _ in range(7):
        cx = rng.uniform(0.05, 0.95) * w
        cy = rng.uniform(0.05, 0.75) * h
        sx = rng.uniform(0.10, 0.30) * w
        sy = rng.uniform(0.05, 0.18) * h
        ang = rng.uniform(-0.9, 0.9)
        rgb = pal["neb"] if rng.random() < 0.6 else pal["alt"]
        acc += (blob(x, y, cx, cy, sx, sy, ang) * rng.uniform(0.06, 0.16) * P["nebula"])[..., None] * (
            np.array(rgb, dtype=np.float32)
        )
    return acc


def stars(rng, acc):
    """Starfield: many faint points, a handful with diffraction spikes."""
    w, h = OUT_W, OUT_H
    x, y = mesh(w, h)
    yy = y / (h - 1)

    n = int(P["stars"])
    sx = rng.integers(0, w, n)
    sy = rng.integers(0, int(h * 0.72), n)                      # stars fade near the horizon
    mag = rng.power(0.55, n) * P["star_gain"]                   # power law: few bright ones
    fade = np.clip(1.15 - yy[sy, sx] * 1.6, 0.05, 1.0)

    layer = np.zeros((h, w), dtype=np.float32)
    np.add.at(layer, (sy, sx), (mag * fade * 1.1).astype(np.float32))
    layer = np.asarray(
        Image.fromarray((np.clip(layer, 0, 1) * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(0.6)
        ),
        dtype=np.float32,
    ) / 255.0
    acc += layer[..., None] * np.array([210, 220, 240], dtype=np.float32)

    # the bright ones get a cross flare
    bright = np.zeros((h, w), dtype=np.float32)
    for _ in range(int(P["flare"])):
        cx, cy = int(rng.integers(0, w)), int(rng.integers(0, int(h * 0.6)))
        s = rng.uniform(5, 12)
        bright += blob(x, y, cx, cy, s * 0.5, s * 0.5) * 0.9
        bright += (blob(x, y, cx, cy, s * 6.0, 0.8) + blob(x, y, cx, cy, 0.8, s * 6.0)) * 0.35
    acc += np.clip(bright, 0, 1)[..., None] * np.array([235, 240, 255], dtype=np.float32) * 0.62


def horizon_grid(rng, acc, pal):
    """Perspective wireframe floor with a vanishing point."""
    w, h = OUT_W, OUT_H
    vy = int(h * P["horizon"])  # horizon line
    cx = w * 0.5

    def draw(d, s):
        vx_s, vy_s = cx * s, vy * s
        # radial lines
        spread = w * 1.9
        for i in range(-26, 27):
            xb = cx + i * (spread / 26.0)
            d.line([(vx_s, vy_s), (xb * s, h * s)], fill=110, width=max(1, s))
        # horizontal lines, exponential spacing towards the horizon
        k = 0
        while k < 60:
            t = 1.0 - 0.80 ** k
            yy = vy + (h - vy) * t
            if yy >= h - 0.5:      # 0.80**k stops shrinking in float64: cap it
                break
            d.line([(0, yy * s), (w * s, yy * s)], fill=int(70 * (1 - t) + 15), width=max(1, s))
            k += 1
        # horizon line itself
        d.line([(0, vy_s), (w * s, vy_s)], fill=95, width=max(1, s))

    mask = line_layer(w, h, draw, blur=0.7)
    arr = np.asarray(mask, dtype=np.float32) / 255.0
    # keep the floor below the horizon only, fade to the sides
    x, y = mesh(w, h)
    fade = np.clip((y - vy) / (h - vy) * 1.25, 0, 1) ** 0.8
    side = np.clip(1.25 - np.abs(x - cx) / (w * 0.62), 0.1, 1.0)
    arr = arr * np.where(y >= vy - 2, fade, 0.0) * side
    arr = arr * P["grid_gain"]
    acc += arr[..., None] * np.array(pal["accent"], dtype=np.float32) * 0.55


def orbital_rings(rng, acc, pal):
    """Large thin arcs sweeping across the upper sky + HUD gauges."""
    w, h = OUT_W, OUT_H

    def draw(d, s):
        specs = [
            ((w * 0.78, h * 0.18), (w * 0.52, h * 0.20), -55, 205, 130),
            ((w * 0.18, h * 0.30), (w * 0.40, h * 0.14), 160, 330, 90),
            ((w * 0.50, h * 0.02), (w * 0.75, h * 0.26), 20, 150, 60),
        ]
        for (cx, cy), (rx, ry), a0, a1, alpha in specs:
            box = [(cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s]
            d.arc(box, a0, a1, fill=alpha, width=max(1, s))
            box2 = [(cx - rx * 1.02) * s, (cy - ry * 1.02) * s, (cx + rx * 1.02) * s, (cy + ry * 1.02) * s]
            d.arc(box2, a0 + 6, a1 - 6, fill=int(alpha * 0.45), width=max(1, s))

    arc = line_layer(w, h, draw, blur=2.2)
    acc += np.asarray(arc, dtype=np.float32)[..., None] / 255.0 * np.array(pal["accent"], dtype=np.float32) * 1.15

    # concentric HUD gauge bottom-left / top-right: ticks only, no text
    if not P["gauge"]:
        return

    def gauge(d, s):
        cx, cy, r = w * 0.13, h * 0.86, min(w, h) * 0.20
        for rr, alpha, wd in ((r, 120, 2), (r * 1.06, 55, 1), (r * 1.16, 32, 1)):
            d.arc([(cx - rr) * s, (cy - rr) * s, (cx + rr) * s, (cy + rr) * s], 285, 415, fill=alpha, width=wd * s)
        for i in range(48):
            a = math.radians(285 + i * 130 / 47.0)
            r1 = r * 0.93
            r2 = r * (1.02 if i % 4 else 1.10)
            d.line(
                [(cx + math.cos(a) * r1) * s, (cy + math.sin(a) * r1) * s,
                 (cx + math.cos(a) * r2) * s, (cy + math.sin(a) * r2) * s],
                fill=110 if i % 4 else 165, width=max(1, s),
            )
        cx2, cy2, r3 = w * 0.88, h * 0.12, min(w, h) * 0.13
        for rr in (r3, r3 * 1.10):
            d.arc([(cx2 - rr) * s, (cy2 - rr) * s, (cx2 + rr) * s, (cy2 + rr) * s], 120, 300, fill=90, width=s)

    hud = line_layer(w, h, gauge, blur=0.8)
    acc += np.asarray(hud, dtype=np.float32)[..., None] / 255.0 * np.array(pal["accent"], dtype=np.float32) * 0.85


def haze(rng, acc, pal):
    """Soft haze hugging the horizon.

    An earlier version drew narrow vertical light shafts; at 2400 px they read
    as dirty smears on the dark palettes, so the calm scene uses a wide low
    band instead - it lifts the floor and separates sky from grid without
    putting any structure behind the cards.
    """
    w, h = OUT_W, OUT_H
    x, y = mesh(w, h)
    vy = h * P["horizon"]
    band = np.exp(-((y - vy) ** 2) / (2 * (h * 0.075) ** 2))
    band *= np.clip(1.15 - np.abs(x - w * 0.5) / (w * 0.72), 0.05, 1.0)
    acc += (band * 0.42 * P["beams"])[..., None] * np.array(pal["neb"], dtype=np.float32)


def autolevel(acc, target=88.0):
    """Normalise exposure across palettes.

    A single multiplier per palette: the deep green/orange/yellow bases came out
    muddy next to red/blue because the palette colours themselves differ in
    luminance. Scaling by the 99.4th percentile puts every sheet in the same
    tonal band, so switching colour does not change how busy the UI feels.
    """
    lum = acc.max(axis=2)
    hi = float(np.percentile(lum, 99.4)) or 1.0
    return acc * (target / hi)


def finish(acc, rng):
    """Vignette, gentle contrast lift and film grain."""
    h, w = acc.shape[:2]
    x, y = mesh(w, h)
    cx, cy = w * 0.5, h * 0.52
    r = np.sqrt(((x - cx) / (w * 0.62)) ** 2 + ((y - cy) / (h * 0.62)) ** 2)
    vig = np.clip(1.12 - 0.55 * r ** 1.7, 0.28, 1.12)[..., None]
    out = acc * vig
    out = np.clip(out, 0, 255)
    # filmic-ish lift so the blacks are not crushed flat
    out = 255.0 * (out / 255.0) ** 1.06
    # dither: a smooth dark gradient on 8 bits bands badly, and JPEG makes it
    # worse. TPDF noise at ~1 LSB hides the steps without looking grainy.
    grain = (rng.random((h, w, 1)) + rng.random((h, w, 1)) - 1.0) * 3.4
    grain = grain.astype(np.float32)
    return np.clip(out + grain, 0, 255).astype(np.uint8)


def render(name, pal):
    rng = np.random.default_rng(SEED + sum(pal["accent"]))
    acc = sky(rng, pal)
    stars(rng, acc)
    orbital_rings(rng, acc, pal)
    horizon_grid(rng, acc, pal)
    haze(rng, acc, pal)
    acc = autolevel(acc)
    return Image.fromarray(finish(acc, rng))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None, help="subset of palette names")
    ap.add_argument("--preset", default="calm", choices=sorted(PRESETS), help="scene intensity")
    ap.add_argument("--out", default=str(pathlib.Path(__file__).parent / "assets"))
    args = ap.parse_args(argv)

    P.update(PRESETS[args.preset])
    outdir = pathlib.Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    names = args.only or list(PALETTES)
    prefix = "epic" if args.preset == "hero" else "epic-calm"
    for name in names:
        pal = PALETTES[name]
        img = render(name, pal)
        path = outdir / f"{prefix}-{name}.jpg"
        img.save(path, "JPEG", quality=QUALITY, optimize=True, progressive=True, subsampling=0)
        print(f"{path}  {path.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
