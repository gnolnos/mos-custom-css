#!/bin/sh
#
# Custom WebUI CSS for MOS - installer
#
#   curl -fsSL https://raw.githubusercontent.com/gnolnos/mos-custom-css/main/install.sh | sh
#
# Downloads the latest release .deb, installs it with dpkg and runs the boot hook.
# The .deb is kept in /boot/optional/plugins/custom-css/<version>/ so the web
# payload can be restored after a MOS update.
set -eu

REPO="gnolnos/mos-custom-css"
PLUGIN_NAME="custom-css"
PLUGIN_DIR="/boot/optional/plugins/${PLUGIN_NAME}"
CONF_DIR="/boot/config/plugins/${PLUGIN_NAME}"
BIN="/usr/bin/plugins/custom-css-query"

log() { printf '[custom-css] %s\n' "$*"; }
die() { printf '[custom-css] ERROR: %s\n' "$*" >&2; exit 1; }

[ "$(id -u)" = "0" ] || die "run as root"
command -v dpkg >/dev/null 2>&1 || die "dpkg not found - is this a MOS node?"
[ -d /boot/optional/plugins ] || die "/boot/optional/plugins missing - is this a MOS node?"

TMP="$(mktemp -d /tmp/custom-css-install.XXXXXX)"
trap 'rm -rf "$TMP"' EXIT

log "resolving latest release..."
TAG="$(curl -fsSL "https://api.github.com/repos/${REPO}/releases/latest" \
  | grep -o '"tag_name"[[:space:]]*:[[:space:]]*"[^"]*"' | head -n 1 | cut -d'"' -f4)"
[ -n "$TAG" ] || die "could not resolve the latest release (no release published yet?)"
VER="${TAG#v}"

SRC="$PLUGIN_DIR/$VER"
mkdir -p "$SRC" "$CONF_DIR/assets"

log "downloading ${TAG}..."
curl -fsSL "https://github.com/${REPO}/archive/refs/tags/${TAG}.tar.gz" -o "$TMP/src.tar.gz" || die "source download failed"
tar xzf "$TMP/src.tar.gz" -C "$TMP"
SRCROOT="$(find "$TMP" -maxdepth 1 -mindepth 1 -type d | head -n 1)"

DEB=""
for url in $(curl -fsSL "https://api.github.com/repos/${REPO}/releases/tags/${TAG}" \
  | grep -o '"browser_download_url"[[:space:]]*:[[:space:]]*"[^"]*"' | cut -d'"' -f4); do
  case "$url" in
    *.deb|*.deb.md5)
      curl -fsSL "$url" -o "$TMP/$(basename "$url")" || die "download failed: $url"
      ;;
  esac
done

DEB_PATH="$(ls -1 "$TMP"/*.deb 2>/dev/null | head -n 1 || true)"
[ -n "$DEB_PATH" ] || die "no .deb asset found in release ${TAG}"
DEB="$(basename "$DEB_PATH")"

if [ -f "$TMP/${DEB}.md5" ]; then
  EXPECTED="$(tr -d ' \n' < "$TMP/${DEB}.md5")"
  ACTUAL="$(md5sum "$DEB_PATH" | cut -d' ' -f1)"
  [ "$EXPECTED" = "$ACTUAL" ] || die "md5 mismatch for ${DEB}"
  log "md5 verified"
fi

cp -f "$DEB_PATH" "$SRC/$DEB"
[ -f "$TMP/${DEB}.md5" ] && cp -f "$TMP/${DEB}.md5" "$SRC/${DEB}.md5"

cp -f "$SRCROOT/functions" "$SRC/functions" 2>/dev/null || true
cp -f "$SRCROOT/page/plugin.config.js" "$SRC/plugin.config.js" 2>/dev/null || true
cp -f "$SRCROOT/template.json" "$PLUGIN_DIR/template.json" 2>/dev/null || true
if [ ! -f "$PLUGIN_DIR/settings.json" ]; then
  cp -f "$SRCROOT/settings.json" "$PLUGIN_DIR/settings.json" 2>/dev/null || true
fi
chmod 755 "$SRC/functions" 2>/dev/null || true

log "installing ${DEB}..."
dpkg -i --force-downgrade "$SRC/$DEB" >/dev/null 2>&1 || dpkg -i --force-downgrade "$SRC/$DEB" || die "dpkg failed"

if [ ! -x "$BIN" ] && [ -f "$TMP/usr/bin/plugins/custom-css-query" ]; then
  install -m 0755 "$TMP/usr/bin/plugins/custom-css-query" "$BIN"
fi

log "applying..."
if [ -f "$SRC/functions" ]; then
  # shellcheck disable=SC1090
  . "$SRC/functions"
  mos_start_after_services || true
fi

python3 "$BIN" status 2>/dev/null | head -c 400 || true
printf '\n'
log "done - open Plugins -> Custom WebUI CSS (/plugins/custom-css) in the MOS WebUI"
