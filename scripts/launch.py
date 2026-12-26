"""Start the Windows demo with a database dedicated to each scenario."""

import argparse
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy import make_url

root = Path(__file__).resolve().parent.parent
os.chdir(root)
load_dotenv()
parser = argparse.ArgumentParser()
parser.add_argument("scenario", choices=["review", "before", "after"])
parser.add_argument("--prepare", action="store_true")
args = parser.parse_args()
db = make_url(os.environ["DATABASE_URL"])
if (
    db.host not in ("127.0.0.1", "localhost")
    or os.environ.get("APP_ENV") != "development"
):
    raise SystemExit("Only local development")
if args.scenario != "review":
    db = db.set(database=db.database + "_" + args.scenario)
os.environ.update(
    DATABASE_URL=db.render_as_string(hide_password=False), SCENARIO=args.scenario
)
print("PanelCost demo", db.database, flush=True)
python = sys.executable
for args_list in [
    ["scripts/databases.py"],
    ["-m", "alembic", "upgrade", "head"],
    ["-m", "backend.seed"],
]:
    subprocess.run([python, *args_list], check=True)
if not args.prepare:
    for port in (8000, 5173):
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                raise SystemExit(f"Port {port} already occupied")
    local = root / ".local"
    local.mkdir(exist_ok=True)
    marker = local / "active"
    stop = local / ("stop-" + uuid4().hex)
    marker.write_text(stop.name, encoding="ascii")
    processes = []
    try:
        processes.append(
            subprocess.Popen(
                [python, "-m", "uvicorn", "backend.main:app", "--port", "8000"]
            )
        )
        processes.append(
            subprocess.Popen(
                ["node", "node_modules/vite/bin/vite.js", "--port", "5173"],
                cwd="frontend",
            )
        )
        while all(p.poll() is None for p in processes):
            if stop.exists():
                break
            time.sleep(0.5)
        if not stop.exists():
            raise SystemExit("Service stopped. Check ports 8000 and 5173.")
    except KeyboardInterrupt:
        pass
    finally:
        for p in processes:
            if p.poll() is None:
                p.terminate()
            p.wait()
        marker.unlink(missing_ok=True)
        stop.unlink(missing_ok=True)
