# Custom WebUI CSS for MOS

MOS port of the unRAID plugin [Custom WebUI CSS](https://github.com/WuSiYu/unraid-custom-css):
write your own CSS and have it injected into every page of the MOS WebUI.

Three sheets, all optional:

| Sheet | Served as | Loaded |
| --- | --- | --- |
| Global CSS | `/_plugins/custom-css/style.css` | every page, both themes |
| Dark theme | `/_plugins/custom-css/style-dark.css` | while the MOS UI runs the dark theme |
| Light theme | `/_plugins/custom-css/style-light.css` | while the MOS UI runs the light theme |

An assets folder serves images/fonts straight from the flash drive:
`/_plugins/custom-css/assets/<file>`.

Everything you type is stored on the flash drive
(`/boot/config/plugins/custom-css/settings.json`), so it survives MOS updates,
container rebuilds and a wiped rootfs.

## Install

### MOS Hub (recommended)

Add this repository once in **MOS Hub → repositories**:

```
https://github.com/gnolnos/mos-hub-templates
```

then install **Custom WebUI CSS** from the Hub plugin list. The Hub resolves the
latest release tag, downloads the `.deb` from the release assets, unpacks the
source there and runs the boot hook — exactly like the manual path below.

### curl (one line)

```sh
curl -fsSL https://raw.githubusercontent.com/gnolnos/mos-custom-css/main/install.sh | sh
```

The installer resolves the newest release, verifies the `.deb` against the
published `.md5`, keeps the package in `/boot/optional/plugins/custom-css/<version>/`
(so the web payload can be restored after an OS update), installs it with `dpkg -i`
and runs the boot hook once.

### From a checkout (no release needed)

```sh
git clone https://github.com/gnolnos/mos-custom-css
cd mos-custom-css
./scripts/install-local.sh --yes      # as root, on the MOS node
```

## Using it

1. Open **Plugins → Custom WebUI CSS** (`/plugins/custom-css`).
2. Type or paste CSS into **Global**, **Dark theme** or **Light theme**.
3. **Save & Apply**, then hard-reload the WebUI (`Ctrl+Shift+R`).

The switch in the header disables the plugin without losing the CSS; **Preview**
applies the editor contents to the page you are on, without saving.

### What "off" means (0.1.2)

Switching the plugin off is a real undo, not just a blank sheet:

- `apply` renders the three sheets empty **and** strips the loader `<script>`
  out of `/var/www/index.html`, so nothing is left pointing at this plugin.
- it also writes `state.js` (`{"enabled":false}`) next to the sheets, and
  `loader.js` asks for that file *before* injecting anything. A browser still
  holding a cached `index.html` with the tag therefore goes back to stock on
  reload, and a node whose plugin is off never flashes the old theme.

Before 0.1.2 the switch only wrote the empty sheets and left the tag in place —
the page looked identical with the plugin "off", because the tag was still
loading (empty) sheets and an old cached `index.html` kept its own copy.

### Which tab?

- **Global** is always loaded. Use it for tweaks that must work in both modes
  (fonts, spacing, hiding menu entries).
- **Dark** / **Light** are loaded only in the matching mode. A theme with a dark
  palette therefore belongs in **Dark**, not in Global — if you paste it into
  Global it will also repaint the light UI.

MOS is a Vuetify 3 SPA: the theme class lives on the app root (`.v-application`),
not on `<html>`, and it is applied *after* the app mounts. `loader.js` watches the
whole tree for that class (plus `#app`, `<html>`, `<body>`) and falls back to the
stored preference / OS setting, so switching MOS between light and dark swaps the
sheet live without a reload.

## Theme samples

`examples/themes/` ships eight ready-made sheets — ported from
[Wh1t3Rose/Unraid-Themes](https://github.com/Wh1t3Rose/Unraid-Themes)
(green, red, purple, blue):

```
unraid-red-dark.css      unraid-red-light.css
unraid-purple-dark.css   unraid-purple-light.css
unraid-blue-dark.css     unraid-blue-light.css
unraid-green-dark.css    unraid-green-light.css
```

Each keeps the original glass palette (accent colours, 12 px radius, 20 px blur,
soft shadow) and rebuilds the look on Vuetify selectors — the unRAID original
cannot be pasted as-is, because 139 of its 307 rules target Dynamix elements that
do not exist in MOS. See `examples/themes/README.md` for the mapping table and
`generate.py` (change four hex values to get a new colour in both modes).

Typical setup: upload a wallpaper as `bg.jpg` in the **Assets** tab, paste
`unraid-<colour>-dark.css` into **Dark theme**, paste `unraid-<colour>-light.css`
into **Light theme**, Save & Apply.

## Where things live

```
/boot/optional/plugins/custom-css/           <- persistent, survives OS updates
    settings.json                           <- the CSS text (written by the plugin page)
    template.json                           <- installed version / repository
    <version>/mos-custom-css-<ver>.deb      <- release package (+ .md5)
    <version>/functions                     <- boot hook, sourced by mos-start
    <version>/plugin.config.js
/boot/config/plugins/custom-css/
    assets/                                 <- your images, fonts, ...
/var/www/mos-plugins/custom-css/            <- generated payload (never edit by hand)
    loader.js  style.css  style-dark.css  style-light.css  remoteEntry.js ...
/usr/bin/plugins/custom-css-query           <- backend helper used by the page
```

The WebUI loader is a single `<script>` tag injected before `</head>` in
`/var/www/index.html`:

```html
<!-- mos-custom-css:begin -->
<script id="mos-custom-css-loader" src="/_plugins/custom-css/loader.js"></script>
<!-- mos-custom-css:end -->
```

On every boot the plugin re-renders the three CSS files from `settings.json`,
re-mirrors the assets folder (files are chmod'd 644 so nginx can read them off the
flash drive) and re-injects that tag if MOS rebuilt `index.html` or wiped the payload.

## Writing CSS for MOS

Colours are **RGB triplets** in CSS variables — no `rgb()` wrapper:

```css
:root {
  --v-theme-primary: 31, 133, 86;      /* rgb(31,133,86) */
  --v-theme-background: 250, 250, 250;
}
.v-theme--dark {
  --v-theme-background: 16, 18, 20;
  --v-theme-surface: 24, 27, 31;
}
.v-card-title { font-weight: 600; }
```

Declare palette values on `:root, html, .v-theme--dark` (or `--light`) at once:
`.v-btn` resolves `--v-theme-primary` from `<html>`, while most components read it
from the themed element.

Other handy handles: `--v-theme-on-surface`, `--v-theme-surface-variant`,
`--v-theme-error`, `--v-theme-secondary`, `--v-border-color`, `--v-border-opacity`.
Any Vuetify class (`v-app-bar`, `v-navigation-drawer`, `v-list-item`, `v-card`,
`v-data-table`, `v-field`, `v-tab`, …) can be targeted; `.v-application` wraps the
whole UI.

### unRAID selectors that do not exist in MOS

`#header`, `#menu`, `.nav-item`, `#content`, `div#displaybox`, `.template`,
`table.tablesorter`, `#background`, and the Dynamix dashboard widgets (fan / disk
tiles inside `.template`) have no counterpart. Map them onto the Vuetify classes
above; the ported themes in `examples/themes/` show the full mapping.

## Using your own images

1. Copy files into `/boot/config/plugins/custom-css/assets/` (SMB, `scp`, Filebrowser…).
2. Open the plugin page → **Assets** → **Sync assets**.
3. Reference them:

```css
body { background-image: url('/_plugins/custom-css/assets/bg.jpg'); }
```

Keep files small — the flash drive is not a CDN. A 10 MB PNG wallpaper is a
noticeable delay on every page load; 1920 px wide JPEG at `-q:v 5` lands around
100–300 KB.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Styles saved but the page is unchanged | Hard-reload (`Ctrl+Shift+R`); the SPA keeps the old sheets |
| CSS in **Dark** has no effect | The UI is in light mode — MOS theme is per-user, set it in **Settings → Theme**, or put the CSS in Global |
| `403` on `/_plugins/custom-css/assets/...` | Files on the flash drive are `0600`; press **Save & Apply** (re-mirrors with `644`) |
| "Loader is not injected" warning | Press **Save & Apply**, or run `python3 /usr/bin/plugins/custom-css-query inject` |
| Everything gone after a MOS update | Reboot (boot hook restores it), or `python3 /usr/bin/plugins/custom-css-query apply` |
| Backend errors in the page | `python3 /usr/bin/plugins/custom-css-query status`, and `journalctl -t "MOS Plugins: Custom CSS"` |
| Stylesheet `404` | `/var/www/mos-plugins/custom-css/` is missing; the boot hook rebuilds it from the `.deb` |
| Page still themed after switching the plugin **off** | Pre-0.1.2 behaviour: the tag stayed in `index.html`. Upgrade to 0.1.2 (or run `python3 /usr/bin/plugins/custom-css-query uninject`), then hard-reload |

## Development

```sh
cd page
npm install
npm run dev        # local harness: Vuetify + mocked MOS API, opens on :5173
npm run build      # -> page/dist/custom-css/ (federation remote)
```

`npm run dev` renders the real component against a fake `/api/v1/mos/plugins`, so the
page can be exercised without a node; the mock and the Vuetify dev setup only exist
inside `if (import.meta.env.DEV)` and never reach the federated bundle.

Backend helper (works against a sandbox, no root needed):

```sh
MOS_CC_ROOT=/tmp/cc-test python3 custom-css-query.py apply
MOS_CC_ROOT=/tmp/cc-test python3 custom-css-query.py status
```

`tests/sandbox-test.sh` builds the `.deb` and runs the whole backend suite inside
`/tmp/cc-test` (render, inject, idempotency, enable/disable, asset mirroring,
self-heal from the `.deb`, uninject).

Two focused checks for the enable/disable contract:

```sh
python3 tests/toggle-test.py          # apply(): on -> off -> on, byte-exact index.html
python3 tests/loader-harness.py 8791 disabled   # then open http://127.0.0.1:8791/
```

`toggle-test.py` asserts the strong property that matters: after `enabled=false`
the `index.html` in the sandbox is **byte-identical** to the upstream file, and
re-enabling restores exactly one loader block. `loader-harness.py` serves a fake
MOS page so `loader.js` can be exercised in a browser with `state.js` saying on
or off — the case where a cached `index.html` still carries the tag.

Release: tag `vX.Y.Z`; GitHub Actions builds the page, packs the `.deb`
(`/var/www/mos-plugins/custom-css` + `/usr/bin/plugins/custom-css-query`) plus its
`.md5` and attaches both to the release — which is what MOS Hub and `install.sh`
consume.

## Licence

MIT — see `LICENSE`. Derived from WuSiYu/unraid-custom-css (MIT); the theme samples
are adapted from Wh1t3Rose/Unraid-Themes. See `THIRD_PARTY.md`.
