#!/usr/bin/env python3
"""Serve a fake MOS page so loader.js can be exercised in a real browser.

Layout served on http://127.0.0.1:PORT/ :
    /                      index.html containing the injected loader block
    /_plugins/custom-css/loader.js
    /_plugins/custom-css/style{-dark,-light,}.css
    /_plugins/custom-css/state.js      <- flip with PUT /state?enabled=false

Run: python3 tests/loader-harness.py <port> <enabled|disabled>
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
STATE = {"enabled": True}

INDEX = """<!doctype html>
<html lang="en">
<head>
  <title>MOS loader harness</title>
  <script type="module" src="/assets/index-BWCYVr34.js"></script>
  <!-- mos-custom-css:begin -->
  <script id="mos-custom-css-loader" src="/_plugins/custom-css/loader.js"></script>
  <!-- mos-custom-css:end -->
</head>
<body style="margin:0;font:14px system-ui">
  <div class="v-application v-theme--light" style="padding:24px">
    <p id="probe">harness</p>
  </div>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype="text/plain; charset=utf-8"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            return self._send(200, INDEX, "text/html; charset=utf-8")
        if path == "/_plugins/custom-css/loader.js":
            with open(os.path.join(REPO, "page/public/loader.js"), "rb") as fh:
                return self._send(200, fh.read(), "application/javascript")
        if path == "/_plugins/custom-css/state.js":
            body = "window.__MOS_CUSTOM_CSS_STATE__ = " + json.dumps(STATE) + ";\n"
            return self._send(200, body, "application/javascript")
        if path.endswith("style.css"):
            return self._send(200, "body { background: rgb(1, 2, 3) !important; }\n", "text/css")
        if path.endswith("style-dark.css"):
            return self._send(200, "body { background: rgb(4, 5, 6) !important; }\n", "text/css")
        if path.endswith("style-light.css"):
            return self._send(200, "body { background: rgb(7, 8, 9) !important; }\n", "text/css")
        if path.startswith("/assets/"):
            return self._send(200, "/* upstream bundle */", "application/javascript")
        return self._send(404, "nope")

    def do_PUT(self):
        if self.path.startswith("/state"):
            from urllib.parse import parse_qs, urlparse

            qs = parse_qs(urlparse(self.path).query)
            STATE["enabled"] = qs.get("enabled", ["true"])[0] != "false"
            return self._send(200, json.dumps(STATE), "application/json")
        return self._send(404, "nope")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    STATE["enabled"] = (sys.argv[2] if len(sys.argv) > 2 else "enabled") != "disabled"
    print("serving on %d enabled=%s" % (port, STATE["enabled"]), flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
