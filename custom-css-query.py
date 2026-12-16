#!/usr/bin/env python3
"""
MOS Custom WebUI CSS - backend helper for the custom-css plugin.

Commands (argv[1], default: status):
  status        JSON summary (settings, rendered files, assets, injection state)
  get           JSON settings as stored on flash
  apply         render settings.json -> CSS files in the web root, sync assets,
                (re)inject the loader script into the SPA index.html
  assets        JSON list of files in the assets folder
  sync-assets   copy /boot/config/plugins/custom-css/assets -> web root assets
  inject        (re)ensure the loader <script> in index.html
  uninject      remove the loader <script> from index.html

Every command is idempotent: the plugin runs "apply" on each boot, so a wiped
rootfs (/var/www, /usr/bin/plugins) is repaired automatically.

Storage layout
  flash (persistent)  /boot/config/plugins/custom-css/assets/     user assets
                      /boot/optional/plugins/custom-css/settings.json
                                                             settings (CSS text)
  web root (ephemeral) /var/www/mos-plugins/custom-css/style.css
                       /var/www/mos-plugins/custom-css/style-dark.css
                       /var/www/mos-plugins/custom-css/style-light.css
                       /var/www/mos-plugins/custom-css/assets/*
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time

PLUGIN = "custom-css"

# MOS_CC_ROOT is only used by the test harness (points every path at a sandbox);
# on a real node it is unset and the absolute paths below are used as-is.
ROOT = os.environ.get("MOS_CC_ROOT", "").rstrip("/")

CONF_DIR = ROOT + "/boot/config/plugins/custom-css"
ASSETS_SRC = os.path.join(CONF_DIR, "assets")
PLUGIN_ROOT = ROOT + "/boot/optional/plugins/custom-css"
SETTINGS = os.path.join(PLUGIN_ROOT, "settings.json")

WEB_DIR = ROOT + "/var/www/mos-plugins/custom-css"
ASSETS_DST = os.path.join(WEB_DIR, "assets")
STATE = os.path.join(WEB_DIR, "state.js")
INDEX = ROOT + "/var/www/index.html"

BEGIN_MARK = "<!-- mos-custom-css:begin -->"
END_MARK = "<!-- mos-custom-css:end -->"
LOADER = '<script id="mos-custom-css-loader" src="/_plugins/custom-css/loader.js"></script>'
BLOCK = "\n" + BEGIN_MARK + "\n" + LOADER + "\n" + END_MARK + "\n"

DEFAULT_CSS = """/* Custom CSS - applied to every page, light and dark theme */
:root {
  /* Example: make the primary colour your own */
  /* --v-theme-primary: 31, 133, 86; */
}
"""

DEFAULT_DARK = """/* Custom CSS - applied only when the dark theme is active */
html.v-theme--dark {
  /* Example: darker app background */
  /* --v-theme-background: 18, 18, 18; */
}
"""

DEFAULT_LIGHT = """/* Custom CSS - applied only when the light theme is active */
"""

DEFAULTS = {
    "enabled": True,
    "css": DEFAULT_CSS,
    "css_dark": DEFAULT_DARK,
    "css_light": DEFAULT_LIGHT,
}


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def read_json(path, fallback):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else fallback
    except Exception:
        return fallback


def write_text(path, text):
    """Write atomically - /boot is vfat, a truncated write loses the file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp-%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def write_json(path, data):
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def get_settings():
    stored = read_json(SETTINGS, {})
    merged = dict(DEFAULTS)
    merged.update(stored)
    if not isinstance(merged.get("enabled"), bool):
        merged["enabled"] = True
    for key in ("css", "css_dark", "css_light"):
        if not isinstance(merged.get(key), str):
            merged[key] = DEFAULTS[key]
    return merged


def size_of(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def extract_payload(dest):
    """Unpack the installed .deb into dest (used to repair a wiped rootfs)."""
    debs = []
    try:
        for tag in sorted(os.listdir(PLUGIN_ROOT)):
            tag_dir = os.path.join(PLUGIN_ROOT, tag)
            if not os.path.isdir(tag_dir):
                continue
            for name in os.listdir(tag_dir):
                if name.endswith(".deb"):
                    debs.append(os.path.join(tag_dir, name))
    except OSError:
        pass
    if not debs:
        return False
    deb = debs[-1]
    if not shutil.which("dpkg-deb"):
        return False
    # Argument list (no shell): the path comes from our own plugin dir listing.
    try:
        proc = subprocess.run(
            ["dpkg-deb", "-x", deb, dest],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        return False
    return proc.returncode == 0


def ensure_webroot():
    """Make sure the federation bundle + static files exist in the web root."""
    if os.path.exists(os.path.join(WEB_DIR, "remoteEntry.js")):
        return True
    tmp = "/tmp/custom-css-payload-%d" % os.getpid()
    try:
        if not extract_payload(tmp):
            return False
        src = os.path.join(tmp, "var/www/mos-plugins/custom-css")
        if not os.path.isdir(src):
            return False
        os.makedirs(WEB_DIR, exist_ok=True)
        for entry in os.listdir(src):
            s = os.path.join(src, entry)
            d = os.path.join(WEB_DIR, entry)
            if os.path.isdir(s):
                shutil.copytree(s, d, dirs_exist_ok=True)
                os.chmod(d, 0o755)
            else:
                shutil.copy2(s, d)
                os.chmod(d, 0o644)
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------- #
# actions
# --------------------------------------------------------------------------- #
def render(settings):
    """Render the three stylesheets into the web root, plus the state flag.

    state.js is what loader.js reads before injecting anything: it lets a page
    that still holds a cached index.html with the loader tag notice that the
    plugin has been switched off.
    """
    os.makedirs(WEB_DIR, exist_ok=True)
    enabled = settings["enabled"]
    payload = {
        "style.css": settings["css"] if enabled else EMPTY_CSS,
        "style-dark.css": settings["css_dark"] if enabled else EMPTY_CSS,
        "style-light.css": settings["css_light"] if enabled else EMPTY_CSS,
    }
    for name, css in payload.items():
        write_text(os.path.join(WEB_DIR, name), css.rstrip() + "\n")
    write_text(
        STATE,
        "window.__MOS_CUSTOM_CSS_STATE__ = "
        + json.dumps({"enabled": bool(enabled), "updated": int(time.time())})
        + ";\n",
    )
    return payload


EMPTY_CSS = "/* custom-css plugin disabled */\n"


def sync_assets():
    """Mirror the flash assets folder into the web root."""
    os.makedirs(WEB_DIR, exist_ok=True)
    if os.path.isdir(ASSETS_DST):
        shutil.rmtree(ASSETS_DST, ignore_errors=True)
    if not os.path.isdir(ASSETS_SRC):
        return 0
    count = 0
    os.makedirs(ASSETS_DST, exist_ok=True)
    for root, _dirs, files in os.walk(ASSETS_SRC):
        rel = os.path.relpath(root, ASSETS_SRC)
        target = ASSETS_DST if rel == "." else os.path.join(ASSETS_DST, rel)
        os.makedirs(target, exist_ok=True)
        for name in files:
            src = os.path.join(root, name)
            dst = os.path.join(target, name)
            try:
                shutil.copy2(src, dst)
                # The flash folder is root-only (0700/0600); nginx runs as
                # www-data and needs the mirrored copy to be world-readable.
                os.chmod(dst, 0o644)
                count += 1
            except OSError:
                pass
    return count


def _strip_block(html):
    # Remove the injected block byte-exactly: BLOCK starts with "\n" and ends
    # with "\n", so eating one newline on each side restores the original head.
    html = re.sub(
        r"\n?" + re.escape(BEGIN_MARK) + r".*?" + re.escape(END_MARK) + r"\n?",
        "",
        html,
        flags=re.DOTALL,
    )
    html = re.sub(
        r'<script[^>]*id="mos-custom-css-loader"[^>]*>\s*</script>',
        "",
        html,
    )
    return html


def inject():
    """Add the loader <script> to index.html (idempotent)."""
    try:
        with open(INDEX, "r", encoding="utf-8") as fh:
            html = fh.read()
    except OSError:
        return False
    clean = _strip_block(html)
    if "</head>" not in clean:
        return False
    patched = clean.replace("</head>", BLOCK + "</head>", 1)
    if patched != html:
        write_text(INDEX, patched)
    return True


def uninject():
    try:
        with open(INDEX, "r", encoding="utf-8") as fh:
            html = fh.read()
    except OSError:
        return False
    clean = _strip_block(html)
    if clean != html:
        write_text(INDEX, clean)
    return True


def list_assets():
    out = []
    if not os.path.isdir(ASSETS_SRC):
        return out
    for root, _dirs, files in os.walk(ASSETS_SRC):
        for name in sorted(files):
            full = os.path.join(root, name)
            rel = os.path.relpath(full, ASSETS_SRC).replace(os.sep, "/")
            try:
                out.append({"name": rel, "size": os.path.getsize(full)})
            except OSError:
                pass
    return sorted(out, key=lambda item: item["name"])


def status():
    settings = get_settings()
    injected = False
    try:
        with open(INDEX, "r", encoding="utf-8") as fh:
            injected = "mos-custom-css-loader" in fh.read()
    except OSError:
        pass
    assets = list_assets()
    return {
        "success": True,
        "enabled": settings["enabled"],
        "css_bytes": len(settings["css"]),
        "css_dark_bytes": len(settings["css_dark"]),
        "css_light_bytes": len(settings["css_light"]),
        "rendered": {
            "style.css": size_of(os.path.join(WEB_DIR, "style.css")),
            "style-dark.css": size_of(os.path.join(WEB_DIR, "style-dark.css")),
            "style-light.css": size_of(os.path.join(WEB_DIR, "style-light.css")),
        },
        "web_root": WEB_DIR,
        "web_root_ready": os.path.exists(os.path.join(WEB_DIR, "remoteEntry.js")),
        "assets_dir": ASSETS_SRC,
        "assets_url": "/_plugins/custom-css/assets/",
        "assets": assets,
        "assets_count": len(assets),
        "index": INDEX,
        "injected": injected,
        "loader_state": {
            "file": STATE,
            "bytes": size_of(STATE),
            "enabled": settings["enabled"],
        },
        "settings_path": SETTINGS,
        "applied_at": time.strftime(
            "%Y-%m-%d %H:%M:%S", time.localtime(size_mtime(os.path.join(WEB_DIR, "style.css")))
        ),
        "plugin": PLUGIN,
    }


def size_mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return time.time()


def main(argv):
    action = (argv[1] if len(argv) > 1 else "status").strip().lower()

    if action == "status":
        print(json.dumps(status(), ensure_ascii=False))
        return 0

    if action == "get":
        print(json.dumps(get_settings(), ensure_ascii=False))
        return 0

    if action == "apply":
        os.makedirs(os.path.join(CONF_DIR, "assets"), exist_ok=True)
        ready = ensure_webroot()
        settings = get_settings()
        render(settings)
        count = sync_assets()
        # Disabling must actually undo the injection: otherwise switching the
        # plugin off leaves the <script> in index.html pointing at empty sheets
        # and nothing on the page changes, which looks like a broken switch.
        if settings["enabled"]:
            injected = inject()
        else:
            uninject()
            injected = False
        result = status()
        result.update(
            {
                "web_root_ready": ready,
                "assets_count": count,
                "injected": injected,
            }
        )
        print(json.dumps(result, ensure_ascii=False))
        ok = ready and (injected or not settings["enabled"])
        return 0 if ok else 1

    if action == "sync-assets":
        count = sync_assets()
        print(json.dumps({"success": True, "assets_count": count}, ensure_ascii=False))
        return 0

    if action == "assets":
        print(json.dumps({"success": True, "assets": list_assets()}, ensure_ascii=False))
        return 0

    if action == "inject":
        print(json.dumps({"success": inject(), "injected": True}, ensure_ascii=False))
        return 0

    if action == "uninject":
        print(json.dumps({"success": uninject(), "injected": False}, ensure_ascii=False))
        return 0

    print(json.dumps({"success": False, "error": "unknown action: %s" % action}))
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except Exception as exc:  # never traceback into the API response
        print(json.dumps({"success": False, "error": str(exc)}))
        sys.exit(1)
