"""Create only missing PanelCost databases on a local cluster."""

import os

from dotenv import load_dotenv
from psycopg import sql
from sqlalchemy import create_engine, make_url, text

load_dotenv()
for name in ("DATABASE_URL", "TEST_DATABASE_URL"):
    url = make_url(os.environ[name])
    if url.host not in ("localhost", "127.0.0.1") or not url.database.startswith(
        "panelcost"
    ):
        raise SystemExit("Only local panelcost databases")
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        if not conn.scalar(
            text("select 1 from pg_database where datname=:name"),
            {"name": url.database},
        ):
            conn.connection.driver_connection.execute(
                sql.SQL("create database {}").format(sql.Identifier(url.database))
            )
        print(url.database, "ready")
