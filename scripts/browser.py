"""Run Vite and a real API against a private schema, also check durability."""

import json
import os
import subprocess
import sys
import time
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy import create_engine, make_url, text

root = Path(__file__).resolve().parent.parent
os.chdir(root)
load_dotenv()
target = make_url(os.environ["TEST_DATABASE_URL"])
assert target.database.endswith("_test") and str(target) != str(
    make_url(os.environ["DATABASE_URL"])
)
admin = create_engine(target)
schema = "pw_" + uuid4().hex
env = {
    **os.environ,
    "APP_ENV": "test",
    "ADMIN_PASSWORD": uuid4().hex,
    "DEMO_PASSWORD": uuid4().hex,
    "DEMO_DATE": "2027-01-18",
    "DATABASE_URL": target.update_query_dict(
        {"options": f"-csearch_path={schema}"}
    ).render_as_string(hide_password=False),
    "WEB_URL": "http://127.0.0.1:5174",
    "API_PROXY": "http://127.0.0.1:8001",
    "WEB_ORIGINS": "http://127.0.0.1:5174",
    "SCENARIO": "review",
}
py = sys.executable


def run(*args):
    subprocess.run(args, env=env, check=True)


def wait(proc, url):
    for _ in range(70):
        if proc.poll() is not None:
            raise RuntimeError("Server stopped")
        try:
            with urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return
        except OSError:
            time.sleep(0.25)
    raise RuntimeError("Server timeout")


def launch():
    p = subprocess.Popen(
        [
            py,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--port",
            "8001",
            "--log-level",
            "warning",
        ],
        env=env,
    )
    wait(p, env["API_PROXY"] + "/health")
    return p


with admin.begin() as con:
    con.execute(text(f"create schema {schema}"))
api = web = None
try:
    run(py, "-m", "alembic", "upgrade", "head")
    run(py, "-m", "backend.seed")
    run(py, "-m", "backend.seed")
    api = launch()
    web = subprocess.Popen(
        ["node", "node_modules/vite/bin/vite.js", "--port", "5174"],
        cwd="frontend",
        env=env,
    )
    wait(web, env["WEB_URL"])
    subprocess.run(
        ["node", "node_modules/@playwright/test/cli.js", "test"],
        cwd="frontend",
        env=env,
        check=True,
    )
    api.terminate()
    api.wait()
    api = launch()
    with create_engine(env["DATABASE_URL"]).connect() as con:
        assert con.scalar(text("select latest from quotes where code='PC-E2E'")) == 2
    client = build_opener(HTTPCookieProcessor(CookieJar()))
    base = env["API_PROXY"] + "/api/v1/"
    body = json.dumps(
        {"username": "manager", "password": env["DEMO_PASSWORD"]}
    ).encode()
    with client.open(
        Request(base + "auth/login", body, {"Content-Type": "application/json"}),
        timeout=8,
    ) as response:
        assert response.status == 200
    with client.open(base + "quotes/PC-E2E", timeout=8) as response:
        assert json.load(response)["version"] == 2
    with client.open(base + "orders/PC-001/reconciliation", timeout=8) as response:
        assert json.load(response)["actual"] == "28060000"
    print("API restart: PC-E2E v2 and PC-001 report present via authenticated HTTP")
finally:
    for p in [web, api]:
        if p:
            p.terminate()
            p.wait()
    with admin.begin() as con:
        con.execute(text(f"drop schema {schema} cascade"))
