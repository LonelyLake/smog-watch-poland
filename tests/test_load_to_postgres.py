from unittest.mock import patch

import pandas as pd
import pytest

from data.load_to_postgres import load_to_postgres


@pytest.fixture
def parquet_file(tmp_path):
    df = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(
                ["2026-06-06T10:00:00Z", "2026-06-06T11:00:00Z"], utc=True
            ),
            "value": [10.0, 12.0],
            "parameter": ["pm25", "pm25"],
            "station": ["kossutha", "kossutha"],
        }
    )
    path = tmp_path / "clean.parquet"
    df.to_parquet(path, index=False)
    return str(path)


@pytest.fixture
def pg_env(monkeypatch):
    monkeypatch.setenv("POSTGRES_USER", "user")
    monkeypatch.setenv("POSTGRES_PASSWORD", "secret")


def test_missing_credentials_raise(monkeypatch, parquet_file) -> None:
    monkeypatch.delenv("POSTGRES_USER", raising=False)
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    with pytest.raises(ValueError, match="POSTGRES_USER"):
        load_to_postgres(parquet_file)


def test_missing_file_raises(pg_env, tmp_path):
    with pytest.raises(FileNotFoundError):
        load_to_postgres(str(tmp_path / "nope.parquet"))


def test_inserts_all_rows_in_one_batch(pg_env, parquet_file):
    with (
        patch("data.load_to_postgres.psycopg2.connect") as connect,
        patch("data.load_to_postgres.execute_values") as exec_values,
    ):
        load_to_postgres(parquet_file)

    connect.assert_called_once()
    rows = exec_values.call_args.args[2]
    assert len(rows) == 2
    assert exec_values.call_args.kwargs["page_size"] == len(rows)
