#!/bin/bash
# Sandbox test for the custom-css MOS plugin: builds the .deb, then exercises
# every backend command inside /tmp/cc-test (nothing under / is touched).
set -uo pipefail

SRC=/tmp/cc-src
VERSION=0.1.0
PKG=custom-css
T=/tmp/cc-test
Q="$SRC/custom-css-query.py"

echo "=== 1. build .deb ==="
rm -rf "$SRC/build/stage"
mkdir -p "$SRC/build/stage/DEBIAN" \
         "$SRC/build/stage/var/www/mos-plugins/$PKG" \
         "$SRC/build/stage/usr/bin/plugins"
cp -a "$SRC/page/dist/$PKG/." "$SRC/build/stage/var/www/mos-plugins/$PKG/"
install -m 0755 "$Q" "$SRC/build/stage/usr/bin/plugins/custom-css-query"
SIZE=$(du -sk "$SRC/build/stage" | cut -f1)
{
  echo "Package: mos-$PKG"
  echo "Version: $VERSION"
  echo "Section: admin"
  echo "Priority: optional"
  echo "Architecture: all"
  echo "Depends: python3"
  echo "Maintainer: gnolnos <gnolnos@users.noreply.github.com>"
  echo "Installed-Size: $SIZE"
  echo "Description: MOS Custom WebUI CSS"
  echo " Inject custom CSS into the MOS WebUI."
} > "$SRC/build/stage/DEBIAN/control"
DEB="mos-$PKG-$VERSION-1+mos-plugin_all.deb"
dpkg-deb --build --root-owner-group "$SRC/build/stage" "$SRC/$DEB" >/dev/null || exit 1
md5sum "$SRC/$DEB" | awk '{print $1}' > "$SRC/$DEB.md5"
echo "built: $DEB ($(stat -c%s "$SRC/$DEB") bytes, md5 $(cat "$SRC/$DEB.md5"))"
echo "--- payload ---"
dpkg-deb -c "$SRC/$DEB" | sed 's/  */ /g' | cut -d' ' -f1,3,6-

echo
echo "=== 2. sandbox ==="
rm -rf "$T"
mkdir -p "$T/var/www" \
         "$T/boot/config/plugins/custom-css/assets" \
         "$T/boot/optional/plugins/custom-css/$VERSION"
cp "$SRC/settings.json" "$T/boot/optional/plugins/custom-css/settings.json"
cp "$SRC/$DEB" "$T/boot/optional/plugins/custom-css/$VERSION/"
cp "$SRC/$DEB.md5" "$T/boot/optional/plugins/custom-css/$VERSION/"
printf '<!doctype html><html><head><title>MOS sandbox</title></head><body><div id="app"></div></body></html>' > "$T/var/www/index.html"
head -c 4096 /dev/urandom > "$T/boot/config/plugins/custom-css/assets/bg.jpg"
mkdir -p "$T/boot/config/plugins/custom-css/assets/fonts"
head -c 512 /dev/urandom > "$T/boot/config/plugins/custom-css/assets/fonts/mono.woff2"
export MOS_CC_ROOT="$T"

echo "--- status before apply ---"
python3 "$Q" status | python3 -m json.tool | head -20

echo "--- apply ---"
python3 "$Q" apply | python3 -m json.tool | head -45
echo "exit=$?"

echo "--- index.html now ---"
cat "$T/var/www/index.html"

echo "--- web root ---"
ls -1 "$T/var/www/mos-plugins/custom-css" | head -20
echo "--- style.css ---"
cat "$T/var/www/mos-plugins/custom-css/style.css"
echo "--- assets mirrored ---"
find "$T/var/www/mos-plugins/custom-css/assets" -type f | sed "s|$T||"

echo
echo "=== 3. idempotency (2nd apply) ==="
python3 "$Q" apply >/dev/null
echo "begin markers: $(grep -c 'mos-custom-css:begin' "$T/var/www/index.html")  loader tags: $(grep -c 'custom-css-loader' "$T/var/www/index.html")  end markers: $(grep -c 'mos-custom-css:end' "$T/var/www/index.html")"

echo
echo "=== 4. disable switch ==="
python3 - "$T" <<'PY'
import json, sys
p = sys.argv[1] + "/boot/optional/plugins/custom-css/settings.json"
d = json.load(open(p))
d["enabled"] = False
d["css"] = "body { color: red; }"
json.dump(d, open(p, "w"), indent=2)
PY
python3 "$Q" apply >/dev/null
echo "style.css when disabled: $(cat "$T/var/www/mos-plugins/custom-css/style.css")"

echo
echo "=== 5. re-enable with real CSS ==="
python3 - "$T" <<'PY'
import json, sys
p = sys.argv[1] + "/boot/optional/plugins/custom-css/settings.json"
d = json.load(open(p))
d["enabled"] = True
d["css"] = ":root { --v-theme-primary: 1, 2, 3; }"
d["css_dark"] = "html.v-theme--dark { --v-theme-background: 16, 18, 20; }"
d["css_light"] = "html.v-theme--light { --v-theme-background: 250, 250, 250; }"
json.dump(d, open(p, "w"), indent=2)
PY
python3 "$Q" apply >/dev/null
echo "style.css      : $(cat "$T/var/www/mos-plugins/custom-css/style.css")"
echo "style-dark.css : $(cat "$T/var/www/mos-plugins/custom-css/style-dark.css")"
echo "style-light.css: $(cat "$T/var/www/mos-plugins/custom-css/style-light.css")"

echo
echo "=== 6. self-heal: wipe web root, apply again ==="
rm -rf "$T/var/www/mos-plugins/custom-css"
python3 "$Q" apply >/dev/null
echo "restored files: $(ls -1 "$T/var/www/mos-plugins/custom-css" | wc -l)"
echo "style.css kept: $(head -c 60 "$T/var/www/mos-plugins/custom-css/style.css")"

echo
echo "=== 7. uninject ==="
python3 "$Q" uninject >/dev/null
cat "$T/var/www/index.html"

echo
echo "=== 8. final status ==="
python3 "$Q" status | python3 -m json.tool | head -30
