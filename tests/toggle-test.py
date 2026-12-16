#!/usr/bin/env python3
"""Toggle test: switching the plugin off must actually undo the injection.

Runs entirely inside a sandbox (MOS_CC_ROOT), nothing under / is touched.
Asserts the four states that matter:

  enabled  -> loader <script> in index.html, real sheets, state.js enabled
  disabled -> no loader <script>, EMPTY sheets, state.js disabled
  disabled again -> still exactly one state, no duplicated markers
  re-enabled -> loader <script> back, real sheets back

    python3 tests/toggle-test.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
QUERY = os.path.join(os.path.dirname(HERE), "custom-css-query.py")

INDEX_TEMPLATE = (
    "<!doctype html><html><head><title>MOS</title>"
    '<script type="module" crossorigin src="/assets/index-BWCYVr34.js"></script>'
    "</head><body><div id=\"app\"></div></body></html>"
)


def run(root, action):
    env = dict(os.environ, MOS_CC_ROOT=root)
    proc = subprocess.run(
        [sys.executable, QUERY, action],
        capture_output=True,
        text=True,
        env=env,
    )
    out = proc.stdout.strip()
    try:
        data = json.loads(out) if out else {}
    except json.JSONDecodeError:
        data = {"raw": out}
    return proc.returncode, data


def write_settings(root, enabled):
    path = os.path.join(root, "boot/optional/plugins/custom-css/settings.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(
            {
                "enabled": enabled,
                "css": "body { color: red; }",
                "css_dark": "/* dark sheet */",
                "css_light": "/* light sheet */",
            },
            fh,
        )


def read_index(root):
    with open(os.path.join(root, "var/www/index.html"), encoding="utf-8") as fh:
        return fh.read()


def read(root, rel):
    with open(os.path.join(root, "var/www/mos-plugins/custom-css", rel), encoding="utf-8") as fh:
        return fh.read()


def main():
    root = tempfile.mkdtemp(prefix="cc-toggle-")
    failures = []

    def check(name, cond, detail=""):
        print(("  PASS  " if cond else "  FAIL  ") + name + ("" if cond else " -> " + str(detail)))
        if not cond:
            failures.append(name)

    try:
        os.makedirs(os.path.join(root, "var/www/mos-plugins/custom-css"), exist_ok=True)
        os.makedirs(os.path.join(root, "boot/config/plugins/custom-css/assets"), exist_ok=True)
        with open(os.path.join(root, "var/www/index.html"), "w", encoding="utf-8") as fh:
            fh.write(INDEX_TEMPLATE)
        # Pretend the federation payload is present so apply() reports ready.
        with open(
            os.path.join(root, "var/www/mos-plugins/custom-css/remoteEntry.js"), "w", encoding="utf-8"
        ) as fh:
            fh.write("/* sandbox */")

        print("1. enabled")
        write_settings(root, True)
        rc, st = run(root, "apply")
        html = read_index(root)
        check("apply exit 0", rc == 0, rc)
        check("loader tag present", 'id="mos-custom-css-loader"' in html, html[-200:])
        check("begin/end markers present", html.count("mos-custom-css:begin") == 1, html)
        check("style-light.css has user CSS", "light sheet" in read(root, "style-light.css"))
        check("state.js says enabled", '"enabled": true' in read(root, "state.js"), read(root, "state.js"))
        check("status injected=true", st.get("injected") is True, st.get("injected"))

        print("2. disabled")
        write_settings(root, False)
        rc, st = run(root, "apply")
        html = read_index(root)
        check("apply exit 0", rc == 0, rc)
        check("loader tag gone", 'id="mos-custom-css-loader"' not in html, html)
        check("no markers left", "mos-custom-css" not in html, html)
        check("style-light.css empty", "plugin disabled" in read(root, "style-light.css"))
        check("style.css empty", "plugin disabled" in read(root, "style.css"))
        check("state.js says disabled", '"enabled": false' in read(root, "state.js"), read(root, "state.js"))
        check("status injected=false", st.get("injected") is False, st.get("injected"))
        check("upstream script untouched", "/assets/index-BWCYVr34.js" in html, html)

        print("3. disabled again (idempotent)")
        rc, _ = run(root, "apply")
        html = read_index(root)
        check("apply exit 0", rc == 0, rc)
        check("index.html byte-identical", html == INDEX_TEMPLATE, repr(html))

        print("4. re-enabled")
        write_settings(root, True)
        rc, st = run(root, "apply")
        html = read_index(root)
        check("apply exit 0", rc == 0, rc)
        check("loader tag back", 'id="mos-custom-css-loader"' in html, html[-300:])
        check("exactly one marker pair", html.count("mos-custom-css:begin") == 1, html)
        check("style-light.css restored", "light sheet" in read(root, "style-light.css"))
        check("state.js enabled again", '"enabled": true' in read(root, "state.js"))
        check("status injected=true", st.get("injected") is True, st.get("injected"))

        print("5. uninject action")
        rc, st = run(root, "uninject")
        html = read_index(root)
        check("uninject strips block", "mos-custom-css" not in html, html)
        check("uninject leaves upstream script", "/assets/index-BWCYVr34.js" in html)
    finally:
        shutil.rmtree(root, ignore_errors=True)

    print()
    if failures:
        print("FAILED: " + ", ".join(failures))
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
