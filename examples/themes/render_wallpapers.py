#!/usr/bin/env python3
"""
Render the per-palette wallpapers shipped in the plugin assets folder.

Each sheet in generate.py points at /_plugins/custom-css/assets/bg-<colour>.jpg,
so a node can switch palette without hunting for a matching photo. The images
are generated here (no stock photography, no licence questions): a vertical
gradient plus a few blurred light blooms, drawn small and upscaled, which
keeps both the look smooth and the files small enough for a USB flash drive.

Run:  python3 render_wallpapers.py        # writes assets/bg-*.jpg
"""

import pathlib
import random

from PIL import Image, ImageDraw, ImageFilter

W, H = 480, 270          # working canvas, upscaled at the end
OUT_W, OUT_H = 2560, 1440
QUALITY = 84

# top colour, bottom colour, bloom colours (brightest last), bloom strength
PALETTES = {
    "blue": dict(gradient=((4, 9, 24), (10, 32, 66)), blooms=[(30, 64, 175), (37, 99, 235), (96, 165, 250)], vignette=0.55),
    "green": dict(gradient=((6, 14, 6), (22, 44, 12)), blooms=[(63, 98, 18), (101, 163, 13), (163, 230, 53)], vignette=0.55),
    "red": dict(gradient=((20, 5, 5), (58, 14, 14)), blooms=[(153, 27, 27), (220, 38, 38), (248, 113, 113)], vignette=0.55),
    "purple": dict(gradient=((12, 6, 24), (40, 18, 76)), blooms=[(109, 40, 217), (147, 51, 234), (192, 132, 252)], vignette=0.55),
    "orange": dict(gradient=((28, 12, 4), (86, 34, 8)), blooms=[(194, 65, 12), (249, 115, 22), (253, 186, 116)], vignette=0.55),
    "space": dict(gradient=((8, 9, 11), (30, 33, 39)), blooms=[(71, 85, 105), (100, 116, 139), (203, 213, 225)], vignette=0.65),
    "pink": dict(gradient=((30, 6, 20), (78, 16, 48)), blooms=[(190, 24, 93), (236, 72, 153), (249, 168, 212)], vignette=0.55),
    "yellow": dict(gradient=((24, 17, 5), (66, 45, 6)), blooms=[(180, 83, 9), (245, 158, 11), (251, 191, 36)], vignette=0.55),
}


def vertical_gradient(size, top, bottom):
    img = Image.new("RGB", (1, size[1]))
    draw = ImageDraw.Draw(img)
    for y in range(size[1]):
        t = y / max(size[1] - 1, 1)
        colour = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.point((0, y), fill=colour)
    return img.resize(size, Image.Resampling.BICUBIC)


def add_blooms(base, blooms, seed):
    rng = random.Random(seed)
    layer = Image.new("RGB", base.size, (0, 0, 0))
    mask = Image.new("L", base.size, 0)
    draw_layer = ImageDraw.Draw(layer)
    draw_mask = ImageDraw.Draw(mask)

    spots = [
        (0.18, 0.22, 0.46, 0.85),
        (0.78, 0.16, 0.40, 0.60),
        (0.62, 0.72, 0.52, 0.70),
        (0.28, 0.86, 0.38, 0.50),
        (0.50, 0.45, 0.30, 0.35),
    ]
    for idx, (cx, cy, radius, strength) in enumerate(spots):
        colour = blooms[idx % len(blooms)]
        jx = cx + rng.uniform(-0.06, 0.06)
        jy = cy + rng.uniform(-0.05, 0.05)
        rx = base.size[0] * radius * (1 + rng.uniform(-0.1, 0.1))
        ry = base.size[1] * radius * (1 + rng.uniform(-0.1, 0.1))
        box = [jx * base.size[0] - rx / 2, jy * base.size[1] - ry / 2,
               jx * base.size[0] + rx / 2, jy * base.size[1] + ry / 2]
        draw_layer.ellipse(box, fill=colour)
        draw_mask.ellipse(box, fill=round(255 * strength))

    layer = layer.filter(ImageFilter.GaussianBlur(base.size[1] * 0.16))
    mask = mask.filter(ImageFilter.GaussianBlur(base.size[1] * 0.16))
    return Image.composite(layer, base, mask)


def add_vignette(img, strength):
    mask = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(mask)
    for i in range(24):
        t = i / 23
        inset_x = img.size[0] * 0.5 * t * 0.9
        inset_y = img.size[1] * 0.5 * t * 0.9
        value = round(255 * strength * (t ** 2.2))
        draw.ellipse([inset_x, inset_y, img.size[0] - inset_x, img.size[1] - inset_y], outline=value)
    mask = mask.filter(ImageFilter.GaussianBlur(img.size[1] * 0.12))
    dark = Image.new("RGB", img.size, (0, 0, 0))
    return Image.composite(dark, img, mask.point(lambda v: round(v * 0.85)))


def render(colour, spec):
    seed = sum(ord(ch) for ch in colour)
    base = vertical_gradient((W, H), *spec["gradient"])
    base = add_blooms(base, spec["blooms"], seed)
    base = add_vignette(base, spec["vignette"])
    big = base.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)
    big = big.filter(ImageFilter.GaussianBlur(0.6))
    return big


def main():
    here = pathlib.Path(__file__).resolve().parent
    out = here / "assets"
    out.mkdir(parents=True, exist_ok=True)
    for colour, spec in PALETTES.items():
        img = render(colour, spec)
        path = out / f"bg-{colour}.jpg"
        img.save(path, "JPEG", quality=QUALITY, optimize=True, progressive=True)
        print(f"{path.name:20} {path.stat().st_size / 1024:7.1f} KB  {OUT_W}x{OUT_H}")


if __name__ == "__main__":
    main()
