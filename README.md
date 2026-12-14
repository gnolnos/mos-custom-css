# Custom WebUI CSS for MOS

MOS port of the unRAID plugin [Custom WebUI CSS](https://github.com/WuSiYu/unraid-custom-css):
write your own CSS and have it injected into every page of the MOS WebUI.

Three sheets, all optional:

| Sheet | File served | Loaded |
| --- | --- | --- |
| Global CSS | `/_plugins/custom-css/style.css` | every page, both themes |
| Dark theme | `/_plugins/custom-css/style-dark.css` | only when `html.v-theme--dark` |
| Light theme | `/_plugins/custom-css/style-light.css` | only when `html.v-theme--light` |

An assets folder lets you serve images/fonts from the flash drive:
`/_plugins/custom-css/assets/<file>`.

## Install

### Manual (from this repo)

```sh
curl -fsSL https://raw.githubusercontent.com/gnolnos/mos-custom-css/main/install.sh | sh
```

Needs a published release (tag `vX.Y.Z`); until the first one exists it exits with
`could not resolve the latest release` — use the checkout path below instead.

The installer downloads the latest release `.deb`, keeps it in
`/boot/optional/plugins/custom-css/<version>/` (so the payload can be restored after
an OS update), installs it with `dpkg -i`, and runs the plugin's boot hook once.

### From a checkout (no release needed)

```sh
./scripts/install-local.sh --yes      # as root, on the MOS node
```

### MOS Hub

Not published to a hub repository yet: `hub/custom-css.json` is the entry prepared for
`gnolnos/mos-hub-templates`, so the plugin is not discoverable from MOS Hub until it is
added there. Use one of the two paths above.

## Where things live

```
/boot/config/plugins/custom-css/            <- persistent, survives OS updates
    assets/                                 <- your images, fonts, ...
/boot/optional/plugins/custom-css/
    settings.json                           <- the CSS text (edited by the plugin page)
    <version>/mos-custom-css-<ver>.deb      <- release package
    <version>/plugin.config.js
    <version>/functions                     <- boot hook, sourced by mos-start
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
re-mirrors the assets folder, and re-injects that tag if MOS rebuilt `index.html`
or wiped the payload. Nothing you type is lost: the text lives on the flash drive.

## Writing CSS for MOS

The MOS WebUI is a Vuetify 3 SPA, so colours are **RGB triplets** in CSS variables:

```css
:root {
  --v-theme-primary: 31, 133, 86;      /* rgb(31,133,86) */
  --v-theme-background: 250, 250, 250;
}
html.v-theme--dark {
  --v-theme-background: 16, 18, 20;
  --v-theme-surface: 24, 27, 31;
}
.card-title { font-weight: 600; }
```

Other handy handles: `--v-theme-on-surface`, `--v-theme-error`, `--v-theme-secondary`,
`--v-border-color`, `--v-border-opacity`, `--v-theme-surface-variant`.
Any element class from the Vuetify app (`v-card`, `v-list`, `v-btn`, …) can be targeted,
and `.v-application` wraps the whole UI.

## Using your own images

1. Copy files into `/boot/config/plugins/custom-css/assets/` (SMB share, `scp`, whatever you like).
2. Open the plugin page → **Assets** tab → **Sync assets**.
3. Reference them:

```css
body { background-image: url('/_plugins/custom-css/assets/bg.jpg'); }
```

Accepted files are anything nginx serves statically; keep them small — the flash
drive is not a CDN.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Styles saved but page unchanged | Hard-refresh (Ctrl+Shift+R) — the SPA keeps old CSS; the plugin page also busts the cache on save |
| "Loader is not injected" warning | Press **Save & Apply**, or run `python3 /usr/bin/plugins/custom-css-query inject` |
| Everything gone after a MOS update | Run `/boot/optional/plugins/custom-css/*/functions` hook by rebooting, or `python3 /usr/bin/plugins/custom-css-query apply` |
| Backend errors in the page | `python3 /usr/bin/plugins/custom-css-query status` on the node, and `journalctl -t "MOS Plugins: Custom CSS"` |
| Stylesheet 404 | Check `/var/www/mos-plugins/custom-css/` exists; the boot hook rebuilds it from the `.deb` |

## Development

```sh
cd page
npm install
npm run dev        # local harness: Vuetify + mocked MOS API, opens on :5173
npm run build      # -> page/dist/custom-css/ (federation remote)
```

`npm run dev` renders the real component against a fake `/api/v1/mos/plugins` so the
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

Install from a checkout, without publishing a release:

```sh
./scripts/install-local.sh --yes      # as root, on the MOS node
```

Release: tag `vX.Y.Z`; GitHub Actions builds the page, packs the `.deb`
(`/var/www/mos-plugins/custom-css` + `/usr/bin/plugins/custom-css-query`) and attaches
it to the release.

## Licence

MIT — see `LICENSE`. Derived from WuSiYu/unraid-custom-css (MIT), see `THIRD_PARTY.md`.
