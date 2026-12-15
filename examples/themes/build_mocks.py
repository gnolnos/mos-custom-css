#!/usr/bin/env python3
"""Emit one mock page per palette so the generated sheets can be screenshotted.

The mock reproduces the Vuetify class names the sheets actually target, so the
screenshot shows what a node would look like. The wallpaper variable is
re-pointed at the local copy because /_plugins/... only exists on a node.
"""

import pathlib
import sys

COLOURS = ["blue", "green", "red", "purple", "orange", "space", "pink", "yellow"]

TEMPLATE = """<!DOCTYPE html>
<html class="v-theme--{mode}">
<head>
<meta charset="utf-8">
<title>{colour} {mode}</title>
<link rel="stylesheet" href="../unraid-{colour}-{mode}.css">
<style>
  :root {{ --mos-theme-bg: url('assets/bg-{colour}.jpg'); }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: Roboto, "Segoe UI", sans-serif; }}
  .v-application {{ min-height: 100vh; }}
  .v-toolbar.v-app-bar {{ display: flex; align-items: center; gap: 10px; height: 64px; padding: 0 14px; position: relative; z-index: 2; }}
  .v-app-bar .v-img {{ width: 46px; height: 36px; }}
  .v-app-bar .v-img img {{ width: 100%; height: 100%; object-fit: contain; }}
  .v-toolbar-title {{ font-size: 1.2rem; font-weight: 500; }}
  .v-spacer {{ flex: 1; }}
  .v-btn {{ background: none; border: 0; font: inherit; cursor: pointer; width: 38px; height: 38px; border-radius: 50%; display: grid; place-items: center; }}
  .v-icon {{ font-size: 19px; }}
  .layout {{ display: grid; grid-template-columns: 208px 1fr; }}
  .v-navigation-drawer {{ padding: 10px 0; min-height: calc(100vh - 64px); }}
  .v-list-item {{ padding: 9px 14px; font-size: .9rem; }}
  .v-list-item--active {{ font-weight: 600; }}
  .v-main {{ padding: 16px; display: grid; gap: 14px; align-content: start; }}
  .row {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }}
  .v-card {{ padding: 14px; }}
  .v-card-title {{ font-size: .95rem; font-weight: 600; padding-bottom: 10px; }}
  .v-card p {{ margin: 0; font-size: .82rem; line-height: 1.5; }}
  .v-data-table {{ width: 100%; border-collapse: collapse; font-size: .8rem; }}
  .v-data-table th, .v-data-table td {{ padding: 7px 9px; text-align: left; }}
  .v-tabs {{ display: flex; gap: 18px; font-size: .85rem; padding: 4px 2px; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: .72rem; }}
  .foot {{ position: fixed; right: 12px; bottom: 10px; font: 600 11px/1 ui-monospace, monospace; opacity: .75; }}
</style>
</head>
<body>
<div class="v-application v-theme--{mode}">
  <header class="v-toolbar v-app-bar">
    <button class="v-btn"><span class="v-icon">&#9776;</span></button>
    <div class="v-img"><img src="mos_white.png" alt="MOS Logo"></div>
    <div class="v-toolbar-title">{Title}</div>
    <div class="v-spacer"></div>
    <button class="v-btn"><span class="v-icon">&#9432;</span></button>
    <button class="v-btn"><span class="v-icon">&#128276;</span></button>
    <button class="v-btn"><span class="v-icon">&#128100;</span></button>
  </header>
  <div class="layout">
    <aside class="v-navigation-drawer">
      <div class="v-list-item v-list-item--active">T&#7893;ng quan</div>
      <div class="v-list-item">Th&#432; m&#7909;c chia s&#7867;</div>
      <div class="v-list-item">Docker</div>
      <div class="v-list-item">M&#225;y &#7843;o</div>
      <div class="v-list-item">C&#224;i &#273;&#7863;t</div>
      <div class="v-list-item">Nh&#7853;t k&#253;</div>
    </aside>
    <main class="v-main">
      <div class="v-tabs">
        <span class="v-tab v-tab--selected">T&#7893;ng quan</span>
        <span class="v-tab">Hi&#7879;u n&#259;ng</span>
        <span class="v-tab">C&#7853;p nh&#7853;t</span>
      </div>
      <div class="row">
        <section class="v-card"><div class="v-card-title">T&#7843;i h&#7879; th&#7889;ng</div><p>CPU 12% &#183; RAM 6.4 / 32 GB<br>Nhi&#7879;t &#273;&#7897; 41&#176;C &#183; 3 qu&#7841;t 780 rpm</p></section>
        <section class="v-card"><div class="v-card-title">Dung l&#432;&#7907;ng</div><p>appdata 412 GB &#183; Media 3.1 TB<br>ZFS pool healthy</p></section>
        <section class="v-card"><div class="v-card-title">Container</div><p>14 &#273;ang ch&#7841;y &#183; 2 d&#7915;ng<br>4 b&#7843;n c&#7853;p nh&#7853;t</p></section>
      </div>
      <section class="v-card">
        <div class="v-card-title">&#272;&#297;a</div>
        <table class="v-data-table">
          <thead><tr><th>T&#234;n</th><th>Dung l&#432;&#7907;ng</th><th>Nhi&#7879;t &#273;&#7897;</th><th>Tr&#7841;ng th&#225;i</th></tr></thead>
          <tbody>
            <tr><td>disk1</td><td>8 TB</td><td>34&#176;C</td><td><span class="badge">T&#7889;t</span></td></tr>
            <tr><td>disk2</td><td>8 TB</td><td>36&#176;C</td><td><span class="badge">T&#7889;t</span></td></tr>
            <tr><td>parity</td><td>10 TB</td><td>38&#176;C</td><td><span class="badge">T&#7889;t</span></td></tr>
          </tbody>
        </table>
      </section>
    </main>
  </div>
  <div class="foot">unraid-{colour}-{mode}</div>
</div>
</body>
</html>
"""


def main():
    dest = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "gallery").resolve()
    dest.mkdir(parents=True, exist_ok=True)
    for colour in COLOURS:
        for mode in ("light", "dark"):
            name = f"mock-{colour}-{mode}.html"
            (dest / name).write_text(
                TEMPLATE.format(colour=colour, mode=mode, Title=colour.capitalize()),
                encoding="utf-8",
            )
            print(dest / name)


if __name__ == "__main__":
    main()
