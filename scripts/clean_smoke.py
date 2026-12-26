"""Install a new Python environment and node_modules in a temporary copy. Never copy secrets."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.request import HTTPCookieProcessor, Request, build_opener
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy import create_engine, make_url, text

root = Path(__file__).resolve().parent.parent
load_dotenv(root / ".env")
test_url = make_url(os.environ["TEST_DATABASE_URL"])
if not test_url.database.endswith("_test"):
    raise RuntimeError("Need *_test database")
schema = "smoke_" + uuid4().hex
engine = create_engine(test_url)
env = {
    **os.environ,
    "APP_ENV": "test",
    "ADMIN_PASSWORD": uuid4().hex,
    "DEMO_PASSWORD": uuid4().hex,
    "SCENARIO": "after",
    "DEMO_DATE": "2027-01-18",
    "DATABASE_URL": test_url.update_query_dict(
        {"options": "-csearch_path=" + schema}
    ).render_as_string(hide_password=False),
    "API_PROXY": "http://127.0.0.1:8012",
    "WEB_ORIGINS": "http://127.0.0.1:5176",
    "PYTHONUTF8": "1",
}
env.pop("VIRTUAL_ENV", None)
with tempfile.TemporaryDirectory(prefix="panelcost-") as tmp:
    folder = Path(tmp)
    for name in ["frontend", "backend", "fixtures"]:
        shutil.copytree(
            root / name,
            folder / name,
            ignore=shutil.ignore_patterns(
                "node_modules", "dist", "test-results", "__pycache__", ".env*"
            ),
        )
    shutil.copy2(root / "alembic.ini", folder)

    def run(*args, cwd=folder):
        subprocess.run(args, cwd=cwd, env=env, check=True)

    python = (
        folder / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    run("uv", "venv", "--python", sys.executable, ".venv")
    run(
        "uv",
        "pip",
        "sync",
        "--link-mode",
        "copy",
        "--python",
        python,
        "backend/requirements.txt",
    )
    run(
        shutil.which("npm.cmd" if os.name == "nt" else "npm"),
        "ci",
        cwd=folder / "frontend",
    )
    print("Clean Python + node_modules installed", flush=True)
    with engine.begin() as c:
        c.execute(text(f"create schema {schema}"))
    procs = []
    try:
        run(python, "-m", "alembic", "upgrade", "head")
        run(python, "-m", "backend.seed")
        run(python, "-m", "backend.seed")
        procs.append(
            subprocess.Popen(
                [python, "-m", "uvicorn", "backend.main:app", "--port", "8012"],
                cwd=folder,
                env=env,
            )
        )
        procs.append(
            subprocess.Popen(
                ["node", "node_modules/vite/bin/vite.js", "--port", "5176"],
                cwd=folder / "frontend",
                env=env,
            )
        )
        client = build_opener(HTTPCookieProcessor(CookieJar()))
        base = env["WEB_ORIGINS"]
        for location in [env["API_PROXY"] + "/health", base]:
            for _ in range(80):
                if any(p.poll() is not None for p in procs):
                    raise RuntimeError("Port busy or startup failed")
                try:
                    with client.open(location, timeout=3) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("Timeout")
        auth = json.dumps(
            {"username": "manager", "password": env["DEMO_PASSWORD"]}
        ).encode()
        with client.open(
            Request(
                base + "/api/v1/auth/login", auth, {"Content-Type": "application/json"}
            )
        ) as response:
            assert response.status == 200
        with client.open(base + "/api/v1/orders/PC-001/reconciliation") as response:
            answer = json.load(response)
            assert answer["actual"] == "28060000" and answer["margin_pct"] == "6.47"
        admin_data = json.dumps(
            {"username": "admin", "password": env["ADMIN_PASSWORD"]}
        ).encode()
        with client.open(
            Request(
                base + "/api/v1/auth/login",
                admin_data,
                {"Content-Type": "application/json"},
            )
        ) as response:
            assert json.load(response)["user"]["role"] == "admin"
        with client.open(base + "/api/v1/admin/users") as response:
            directory = json.load(response)
            assert len(directory["users"]) == 5 and len(directory["labels"]) == 12
        print(
            "Clean start, migrations, repeated seed, Vite proxy, login, reconciliation and admin access OK"
        )
    finally:
        for p in procs:
            if p.poll() is None:
                p.terminate()
            p.wait()
        with engine.begin() as c:
            c.execute(text(f"drop schema {schema} cascade"))
