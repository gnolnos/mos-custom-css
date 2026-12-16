#!/bin/bash
# Build + install custom-css 0.1.2 on this MOS node, preserving the per-node
# logo hook that lives only on the node's functions file.
set -euo pipefail

PR=/boot/optional/plugins/custom-css
OLD_DEB="$PR/0.1.1/mos-custom-css-0.1.1-1%2Bmos-plugin_all.deb"
NEW_DIR="$PR/0.1.2"
NEW_DEB_NAME='mos-custom-css-0.1.2-1%2Bmos-plugin_all.deb'

echo "== 1. stage from the installed 0.1.1 payload =="
rm -rf /tmp/ccbuild
mkdir -p /tmp/ccbuild
dpkg-deb -R "$OLD_DEB" /tmp/ccbuild/stage

echo "== 2. drop in the 0.1.2 sources =="
install -m 0755 /tmp/custom-css-query.py /tmp/ccbuild/stage/usr/bin/plugins/custom-css-query
install -m 0644 /tmp/loader.js /tmp/ccbuild/stage/var/www/mos-plugins/custom-css/loader.js
sed -i 's/^Version: .*/Version: 0.1.2/' /tmp/ccbuild/stage/DEBIAN/control
s=$(du -sk /tmp/ccbuild/stage | cut -f1)
sed -i "s/^Installed-Size: .*/Installed-Size: $s/" /tmp/ccbuild/stage/DEBIAN/control
grep -E '^(Package|Version|Installed-Size):' /tmp/ccbuild/stage/DEBIAN/control

echo "== 3. build the .deb =="
dpkg-deb --build --root-owner-group /tmp/ccbuild/stage "/tmp/$NEW_DEB_NAME" >/dev/null
md5sum "/tmp/$NEW_DEB_NAME" | awk '{print $1}' > /tmp/deb.md5
echo "md5=$(cat /tmp/deb.md5) size=$(stat -c%s "/tmp/$NEW_DEB_NAME")"

echo "== 4. install the tag dir (functions keeps the logo hook) =="
mkdir -p "$NEW_DIR"
install -m 0644 "/tmp/$NEW_DEB_NAME" "$NEW_DIR/"
install -m 0644 /tmp/deb.md5 "$NEW_DIR/$NEW_DEB_NAME.md5"
install -m 0644 /tmp/plugin.config.js "$NEW_DIR/plugin.config.js"
sed 's|head -n 1)"|sort -V \| tail -n 1)"|' "$PR/0.1.1/functions" > /tmp/functions.new
install -m 0755 /tmp/functions.new "$NEW_DIR/functions"
grep -n 'sort -V' "$NEW_DIR/functions"
grep -n 'mos-logo' "$NEW_DIR/functions"

echo "== 5. park the 0.1.1 deb so nothing restores the old payload =="
mkdir -p "$PR/0.1.1/superseded"
mv -f "$PR/0.1.1/mos-custom-css-0.1.1-1%2Bmos-plugin_all.deb" "$PR/0.1.1/superseded/" 2>/dev/null || true
mv -f "$PR/0.1.1/mos-custom-css-0.1.1-1%2Bmos-plugin_all.deb.md5" "$PR/0.1.1/superseded/" 2>/dev/null || true

echo "== 6. dpkg -i =="
dpkg -i "$NEW_DIR/$NEW_DEB_NAME" 2>&1 | tail -3
dpkg -l mos-custom-css | tail -1

echo "== 7. apply =="
python3 /usr/bin/plugins/custom-css-query apply | head -c 500; echo
echo "-- state.js --"; cat /var/www/mos-plugins/custom-css/state.js
echo "-- index injection count --"; grep -c 'mos-custom-css' /var/www/index.html
echo "-- webroot deb selection (self-heal glob) --"; ls -1 "$PR"/*/*.deb 2>/dev/null
