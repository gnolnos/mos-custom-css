#!/bin/bash
#
# Install the plugin on THIS node straight from a source checkout, without a
# published release: builds the .deb locally with dpkg-deb and installs it the
# same way MOS Hub would.
#
#   ./scripts/install-local.sh --yes
#
# Run it from the repo root (page/dist/custom-css must exist: `npm run build`).
set -euo pipefail

[ "${1:-}" = "--yes" ] || { echo "refusing without --yes (this installs a system plugin)" >&2; exit 1; }
[ "$(id -u)" = "0" ] || { echo "run as root" >&2; exit 1; }

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PKG=custom-css
PLUGIN_DIR="/boot/optional/plugins/$PKG"
CONF_DIR="/boot/config/plugins/$PKG"
BIN="/usr/bin/plugins/custom-css-query"

[ -d "$ROOT/page/dist/$PKG" ] || { echo "page/dist/$PKG missing - run: cd page && npm run build" >&2; exit 1; }

VERSION="$(grep -o "version: *'[^']*'" "$ROOT/page/plugin.config.js" | head -n1 | cut -d"'" -f2)"
VERSION="${VERSION:-0.0.0}"
DEB="mos-$PKG-$VERSION-1+mos-plugin_all.deb"
STAGE="$(mktemp -d /tmp/cc-stage.XXXXXX)"
trap 'rm -rf "$STAGE"' EXIT

mkdir -p "$STAGE/DEBIAN" "$STAGE/var/www/mos-plugins/$PKG" "$STAGE/usr/bin/plugins"
cp -a "$ROOT/page/dist/$PKG/." "$STAGE/var/www/mos-plugins/$PKG/"
install -m 0755 "$ROOT/custom-css-query.py" "$STAGE/usr/bin/plugins/custom-css-query"
{
  echo "Package: mos-$PKG"
  echo "Version: $VERSION"
  echo "Section: admin"
  echo "Priority: optional"
  echo "Architecture: all"
  echo "Depends: python3"
  echo "Maintainer: gnolnos <gnolnos@users.noreply.github.com>"
  echo "Installed-Size: $(du -sk "$STAGE" | cut -f1)"
  echo "Description: MOS Custom WebUI CSS"
  echo " Local source build."
} > "$STAGE/DEBIAN/control"

OUT="$(mktemp -d /tmp/cc-deb.XXXXXX)"
dpkg-deb --build --root-owner-group "$STAGE" "$OUT/$DEB" >/dev/null
md5sum "$OUT/$DEB" | awk '{print $1}' > "$OUT/$DEB.md5"

mkdir -p "$PLUGIN_DIR/$VERSION" "$CONF_DIR/assets"
cp -f "$OUT/$DEB" "$PLUGIN_DIR/$VERSION/"
cp -f "$OUT/$DEB.md5" "$PLUGIN_DIR/$VERSION/"
cp -f "$ROOT/functions" "$PLUGIN_DIR/$VERSION/functions"
cp -f "$ROOT/page/plugin.config.js" "$PLUGIN_DIR/$VERSION/plugin.config.js"
cp -f "$ROOT/template.json" "$PLUGIN_DIR/template.json"
[ -f "$PLUGIN_DIR/settings.json" ] || cp -f "$ROOT/settings.json" "$PLUGIN_DIR/settings.json"
chmod 755 "$PLUGIN_DIR/$VERSION/functions"

echo "installing $DEB ..."
dpkg -i --force-downgrade "$PLUGIN_DIR/$VERSION/$DEB" >/dev/null
[ -x "$BIN" ] && chmod 755 "$BIN"

# shellcheck disable=SC1090
. "$PLUGIN_DIR/$VERSION/functions"
mos_start_after_services

echo "--- status ---"
python3 "$BIN" status | sed 's/,/,&/g' | tr ',' '\n' | head -n 25
rm -rf "$OUT"
