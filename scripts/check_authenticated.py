"""Replay the original preview suite with session cookies; keep original assertions."""

import json
import os
import runpy
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, Request, build_opener, install_opener

from dotenv import load_dotenv

load_dotenv()
opener = build_opener(HTTPCookieProcessor(CookieJar()))
url = "http://127.0.0.1:8000/api/v1/auth/"


def post(path, data):
    with opener.open(
        Request(
            url + path, json.dumps(data).encode(), {"Content-Type": "application/json"}
        ),
        timeout=8,
    ) as response:
        assert response.status == 200


post("login", {"username": "sales", "password": os.environ["DEMO_PASSWORD"]})
try:
    install_opener(opener)
    runpy.run_path("fixtures/check_preview.py", run_name="__main__")
finally:
    post("logout", {})
