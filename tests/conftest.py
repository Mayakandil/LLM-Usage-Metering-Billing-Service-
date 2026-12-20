import os
import pytest
import psycopg
import main

from contextlib import nullcontext
from fastapi.testclient import TestClient
from init_db import create_tables


@pytest.fixture
def db_client(monkeypatch):

    test_url = os.getenv("TEST_DATABASE_URL")

    if not test_url:
        raise RuntimeError("TEST_DATABASE_URL is missing")

    connection = psycopg.connect(test_url, connect_timeout=5)

    try:
        if connection.info.dbname != "billing_test_db":
            raise RuntimeError("Wrong testing database")

        create_tables(connection)

        monkeypatch.setattr(
            main,
            "get_connection",
            lambda: nullcontext(connection)
        )

        with TestClient(main.app) as client:
            yield client

    finally:
        connection.rollback()
        connection.close()