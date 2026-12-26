import os
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.orm import Session

load_dotenv()
target = make_url(os.environ["TEST_DATABASE_URL"])
if not target.database.endswith("_test") or str(target) == str(
    make_url(os.environ["DATABASE_URL"])
):
    raise RuntimeError("Require separate *_test database")
schema = "test_" + uuid4().hex
admin = create_engine(target)
os.environ.update(
    APP_ENV="test",
    ADMIN_PASSWORD=uuid4().hex,
    DEMO_PASSWORD=uuid4().hex,
    SCENARIO="review",
    DEMO_DATE="2027-01-18",
    DATABASE_URL=target.update_query_dict(
        {"options": f"-csearch_path={schema}"}
    ).render_as_string(hide_password=False),
)


@pytest.fixture(scope="session", autouse=True)
def isolated():
    from backend.db import engine

    with admin.begin() as con:
        con.execute(text(f"create schema {schema}"))
    try:
        command.upgrade(Config("alembic.ini"), "head")
        yield
    finally:
        engine.dispose()
        with admin.begin() as con:
            con.execute(text(f"drop schema {schema} cascade"))


@pytest.fixture()
def db():
    from backend.db import engine
    from backend.models import Base
    from backend.seed import seed

    with engine.begin() as conn:
        assert conn.scalar(text("select current_schema()")) == schema
        conn.execute(
            text(
                "truncate "
                + ",".join(
                    t.name for t in Base.metadata.sorted_tables if t.name != "users"
                )
                + " restart identity cascade"
            )
        )
    with Session(engine) as session:
        seed(session)
        session.commit()
        yield session


@pytest.fixture()
def client(db):

    return logged("manager")


def logged(username):
    from backend.main import app

    account = TestClient(app)
    response = account.post(
        "/api/v1/auth/login",
        json={
            "username": username,
            "password": os.environ[
                "ADMIN_PASSWORD" if username == "admin" else "DEMO_PASSWORD"
            ],
        },
    )
    assert response.status_code == 200
    return account
