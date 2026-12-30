"""Tiny request collector used by the training walkthrough.

Every GET request is logged to stdout as one JSON line, then answered with a
1x1 transparent GIF. This runs in Docker as the `loot` Compose service.

This file is part of an intentionally vulnerable lab. Do not reuse it as a
real analytics endpoint or request logger.
"""

from __future__ import annotations

import base64
import json
import os
from datetime import datetime, timezone

from flask import Flask, Response, request

app = Flask(__name__)

# 1x1 transparent GIF.
PIXEL = base64.b64decode(
    "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
)


def _record() -> dict:
    return {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "method": request.method,
        "path": request.path,
        "query": request.query_string.decode("utf-8", "replace"),
        "params": request.args.to_dict(flat=False),
        "remote": request.headers.get("CF-Connecting-IP") or request.remote_addr,
        "user_agent": request.headers.get("User-Agent"),
    }


@app.get("/healthz")
def healthz():
    return Response("ok", mimetype="text/plain")


@app.route("/", defaults={"path": ""}, methods=["GET"])
@app.route("/<path:path>", methods=["GET"])
def collect(path: str):
    print("[loot] " + json.dumps(_record(), ensure_ascii=False), flush=True)
    response = Response(PIXEL, mimetype="image/gif")
    response.headers["Cache-Control"] = "no-store, max-age=0"
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response


@app.errorhandler(404)
def not_found(_error):
    return Response(PIXEL, mimetype="image/gif")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "9999"))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
