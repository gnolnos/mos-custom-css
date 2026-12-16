#!/usr/bin/env python3
"""Build the review sheet + gallery page for the epic/space wallpaper set.

Outputs (both disposable previews, kept out of git):
    assets/../gallery/epic-sheet.png   contact sheet, 8 palettes
    assets/../gallery/epic-gallery.html gallery page for the preview pane

Run:  python3 build_epic_gallery.py
"""

import base64
import pathlib

from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).parent
ASSETS = HERE / "assets"
OUT = HERE / "gallery"
ORDER = ["blue", "green", "red", "purple", "orange", "space", "pink", "yellow"]
LABELS = {
    "blue": "Blue / BachHo",
    "green": "Green",
    "red": "Red / ChuTuoc",
    "purple": "Purple / HuyenVu",
    "orange": "Orange",
    "space": "Space",
    "pink": "Pink",
    "yellow": "Yellow",
}
FONT_CANDIDATES = [
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def font(size):
    for path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def contact_sheet():
    tw, th = 760, 428          # thumb 16:9
    pad, cap = 24, 44
    cols, rows = 2, 4
    W = pad + cols * (tw + pad)
    H = pad + rows * (th + cap + pad)
    sheet = Image.new("RGB", (W, H), (9, 11, 15))
    draw = ImageDraw.Draw(sheet)
    for i, name in enumerate(ORDER):
        c, r = i % cols, i // cols
        x = pad + c * (tw + pad)
        y = pad + r * (th + cap + pad)
        src = ASSETS / f"epic-calm-{name}.jpg"
        if not src.exists():
            continue
        img = Image.open(src).convert("RGB").resize((tw, th), Image.LANCZOS)
        sheet.paste(img, (x, y))
        draw.rectangle([x, y, x + tw - 1, y + th - 1], outline=(38, 44, 54))
        draw.text((x + 2, y + th + 10), LABELS.get(name, name), font=font(26), fill=(226, 232, 240))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "epic-sheet.png"
    sheet.save(path, optimize=True)
    print(f"{path}  {path.stat().st_size / 1024:.0f} KB  {W}x{H}")
    return path


def b64(path):
    return base64.b64encode(path.read_bytes()).decode()


def gallery():
    cards = []
    for name in ORDER:
        src = ASSETS / f"epic-calm-{name}.jpg"
        if not src.exists():
            continue
        cards.append(
            f"""<figure class="shot">
  <img src="data:image/jpeg;base64,{b64(src)}" alt="{LABELS.get(name, name)}">
  <figcaption><b>{LABELS.get(name, name)}</b><span>epic-calm-{name}.jpg</span></figcaption>
</figure>"""
        )

    hero = ""
    if (ASSETS / "epic-blue.jpg").exists():
        hero = f"""<figure class="shot">
  <img src="data:image/jpeg;base64,{b64(ASSETS / 'epic-blue.jpg')}" alt="hero blue">
  <figcaption><b>Hero (drama cao) — blue</b><span>epic-blue.jpg · cùng cảnh, grid sáng + HUD + sao nhiều hơn</span></figcaption>
</figure>"""

    blue = b64(ASSETS / "epic-calm-blue.jpg") if (ASSETS / "epic-calm-blue.jpg").exists() else ""
    html = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>Epic / Space wallpapers — duyệt</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{ margin:0;padding:28px 32px 60px;background:var(--background,#0a0c11);color:var(--foreground,#e5e7eb);
         font-family:var(--app-font,system-ui,-apple-system,Segoe UI,sans-serif); }}
  h1 {{ font-size:22px;margin:0 0 6px;letter-spacing:.2px; }}
  p.lead {{ margin:0 0 26px;color:var(--muted-foreground,#94a3b8);font-size:14px;max-width:78ch;line-height:1.55; }}
  h2 {{ font-size:15px;text-transform:uppercase;letter-spacing:.12em;color:var(--muted-foreground,#94a3b8);
        margin:34px 0 14px;font-weight:600; }}
  .grid {{ display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:18px; }}
  .shot {{ margin:0;border:1px solid var(--border,#242a35);border-radius:12px;overflow:hidden;
           background:var(--card,#11141a); }}
  .shot img {{ display:block;width:100%;height:auto; }}
  figcaption {{ display:flex;justify-content:space-between;gap:12px;padding:10px 12px;font-size:12.5px;
                color:var(--muted-foreground,#94a3b8); }}
  figcaption b {{ color:var(--foreground,#e5e7eb);font-weight:600; }}
  .mock {{ position:relative;border:1px solid var(--border,#242a35);border-radius:12px;overflow:hidden;
           aspect-ratio:16/9;background-image:url("data:image/jpeg;base64,{blue}");background-size:cover;
           background-position:center; }}
  .bar {{ height:44px;background:rgba(29,78,216,.94);display:flex;align-items:center;gap:10px;
          padding:0 14px;color:#fff;font-size:12.5px;font-weight:600;letter-spacing:.04em; }}
  .dot {{ width:9px;height:9px;border-radius:50%;background:rgba(255,255,255,.85); }}
  .body {{ padding:14px;display:grid;grid-template-columns:repeat(3,1fr);gap:12px; }}
  .card {{ background:rgba(17,20,26,.62);backdrop-filter:blur(14px) saturate(150%);
           border:1px solid rgba(148,163,184,.24);border-radius:10px;padding:12px;color:#e5e7eb;font-size:12px; }}
  .card h3 {{ margin:0 0 8px;font-size:12px;color:#cbd5e1;font-weight:600; }}
  .meter {{ height:6px;border-radius:3px;background:rgba(148,163,184,.25);overflow:hidden;margin-top:8px; }}
  .meter i {{ display:block;height:100%;width:62%;background:linear-gradient(90deg,#60a5fa,#a5b4fc); }}
  table {{ width:100%;border-collapse:collapse;font-size:11.5px;margin-top:12px;
           background:rgba(17,20,26,.58);backdrop-filter:blur(10px);border-radius:10px;overflow:hidden; }}
  th,td {{ text-align:left;padding:7px 10px;border-bottom:1px solid rgba(148,163,184,.18); }}
  th {{ color:#94a3b8;font-weight:600; }}
  .note {{ margin-top:34px;padding:14px 16px;border-left:3px solid #1d4ed8;background:rgba(29,78,216,.10);
           border-radius:0 10px 10px 0;font-size:13px;line-height:1.6;color:#cbd5e1; }}
  code {{ background:rgba(148,163,184,.16);padding:1px 5px;border-radius:4px;font-size:12px; }}
</style></head><body>
<h1>Epic / Space / Technology — bộ nền mới để duyệt</h1>
<p class="lead">Cùng một bố cục cho cả 8 bảng màu: nền vũ trụ tối, tinh vân theo màu chủ đạo, starfield có
lóe sáng, vòng quỹ đạo mờ, và grid phối cảnh ở đáy (đẩy xuống 74% chiều cao, làm mờ 1/3) để không tranh
chấp với card dữ liệu. File ~70 KB mỗi tấm, 2400×1350.</p>

<h2>1 · 8 bảng màu (bản calm — dùng được cho dashboard)</h2>
<div class="grid">{''.join(cards)}</div>

<h2>2 · Nếu chọn hướng "hero" (drama hơn)</h2>
<div class="grid">{hero}</div>

<h2>3 · Thử độ đọc: nền epic + card kính mờ (giả lập MOS)</h2>
<div class="mock">
  <div class="bar"><span class="dot"></span><span>BACHHO · MOS</span></div>
  <div class="body">
    <div class="card"><h3>CPU</h3>18%<div class="meter"><i style="width:18%"></i></div></div>
    <div class="card"><h3>RAM</h3>9.4 / 16 GB<div class="meter"><i style="width:58%"></i></div></div>
    <div class="card"><h3>Array</h3>healthy · 12 disk<div class="meter"><i style="width:100%"></i></div></div>
  </div>
  <table>
    <tr><th>Container</th><th>Status</th><th>CPU</th><th>RAM</th></tr>
    <tr><td>jellyfin</td><td>running</td><td>3%</td><td>412 MB</td></tr>
    <tr><td>home-assistant</td><td>running</td><td>1%</td><td>388 MB</td></tr>
    <tr><td>immich-server</td><td>running</td><td>6%</td><td>704 MB</td></tr>
  </table>
</div>

<div class="note">Chọn giúp tôi: <b>(a)</b> đi theo bản calm cho cả 8 màu, <b>(b)</b> calm nhưng đậm drama hơn
một chút, hay <b>(c)</b> chia hai bộ — calm cho MOS, hero cho Unraid ThanhLong (màn login). Và chốt 6 màu
nào đi sang repo Unraid.</div>
</body></html>"""
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "epic-gallery.html"
    path.write_text(html, encoding="utf-8")
    print(f"{path}  {path.stat().st_size / 1024:.0f} KB")
    return path


if __name__ == "__main__":
    contact_sheet()
    gallery()
