# Ported unRAID themes for MOS

These are ports of the [Wh1t3Rose/Unraid-Themes](https://github.com/Wh1t3Rose/Unraid-Themes)
glass themes (`Unraid-{Green,Red,Blue,Purple}-Beta.css`, all ~31 KB, 307 rules each).

## Why they cannot be pasted as-is

The originals target unRAID's Dynamix DOM. Measured on a real MOS WebUI:

| | |
|---|---|
| Rules targeting unRAID-only selectors (`#header`, `#menu`, `.nav-item`, `table.tablesorter`, `div#displaybox`, `.template`, …) | 139 / 307 |
| Rules that know Vuetify (`.v-*`, `--v-theme-*`) | 0 |
| Elements matched on a MOS page | **0** |

Pasting the raw file into the plugin changes exactly one thing: the `<body>`
background colour. Cards, buttons, tables and tabs keep the stock Vuetify look.

## What the ports do

Each file keeps the palette block from the original (`--custom-dashboard-tile-*`,
accent colours, glass values) and adds a mapping layer onto Vuetify 3:

| unRAID | MOS |
|---|---|
| `#header` | `.v-app-bar` |
| `#menu`, `.nav-item` | `.v-navigation-drawer .v-list-item` |
| `div#displaybox`, `.template` | `.v-card` |
| `table.tablesorter` | `.v-data-table` |
| `#content`, `body` | `.v-main`, `.v-application` |

`--v-theme-*` triplets are declared on `:root`, `<html>`, `.v-theme--dark` and
`.v-application`: Vuetify reads them from different elements, and `.v-btn`
resolves `--v-theme-primary` from `<html>`.

Not portable (no MOS equivalent, dropped): Dynamix dashboard widgets (fan /
disk tiles), docker icon colours inside `.template`, the unRAID banner gradient,
per-menu Dynamix colouring.

## Usage

1. Upload a wallpaper into the plugin's **Assets** tab as `bg.jpg`
   (the source `walls/*.jpg` files are 2–11 MB; resize to 1920 px wide and
   quality ~5 with ffmpeg, which lands around 100–300 KB).
2. Paste one of these files into the **Dark theme** tab.
3. Save & Apply, then hard-reload the WebUI.

Wallpaper URL used by the CSS: `/_plugins/custom-css/assets/bg.jpg`.

Swapping colour = changing the hex values in the top `:root` block:
`--custom-theme-accent`, `-accent-strong`, `-text`, `-icon`, `-icon-hover`,
`-nav-line`, plus the `--v-theme-*` triplets right below.
