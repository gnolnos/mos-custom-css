# Third party

## Custom WebUI CSS (unRAID)

- Source: https://github.com/WuSiYu/unraid-custom-css
- Licence: MIT
- What we took: the feature set (enable switch, global sheet, extra sheet for the
  dark/"Black" theme, user asset folder served over the web), the default CSS
  comment blocks, and the CSS variable documentation wording.

The MOS port is a rewrite: unRAID's `.plg` shell hooks + PHP/HTML settings page
became a MOS plugin (Module Federation page + `settings.json` + a Python helper in
`/usr/bin/plugins`). No code from the unRAID plugin is executed on MOS.

## Theme palettes and the glass look

- Colour values: the **Tailwind CSS 3 colour scale** (e.g. `lime-800 #3f6212`,
  `blue-700 #1d4ed8`, `red-700 #b91c1c`, `violet-700 #6d28d9`, `orange-700 #c2410c`,
  `pink-700 #be185d`, `amber-700 #b45309`), Licence: MIT,
  https://github.com/tailwindlabs/tailwindcss (Copyright (c) Tailwind Labs, Inc.).
  Colour values are facts rather than protectable expression, credited here because
  that is where they come from.
- [Wh1t3Rose/Unraid-Themes](https://github.com/Wh1t3Rose/Unraid-Themes) is credited
  as the **inspiration** for a glass theme over a wallpaper on a NAS web UI. That
  repository carries **no licence file** ("all rights reserved"), so nothing from it
  is reproduced: no rule, no selector list, no asset. Earlier revisions of the
  generated sheets described the palette as "MIT-ish, from Wh1t3Rose" — that wording
  was wrong on both counts and has been removed. The sheets target Vuetify 3 (MOS),
  not unRAID's Dynamix DOM, and every alpha, radius, blur and shadow value was
  chosen and measured in this project.
- Comment banners reproduce the palette name only (`Blue glass`, `Red glass`, ...),
  not any wording from another project.

## Generated assets

`examples/themes/assets/bg-*.jpg` and `epic-calm-*.jpg` are drawn from scratch by
`render_wallpapers.py` / `render_futuristic.py` with numpy + Pillow — no stock
photography, no third-party artwork.

