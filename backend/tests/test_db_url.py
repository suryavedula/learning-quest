from app.db import normalize_url


def test_postgres_scheme_rewritten_for_psycopg3():
    assert normalize_url("postgres://u:p@h/db?sslmode=require") == "postgresql+psycopg://u:p@h/db?sslmode=require"
    assert normalize_url("postgresql://u:p@h/db") == "postgresql+psycopg://u:p@h/db"


def test_other_urls_unchanged():
    assert normalize_url("sqlite:///./quest.db") == "sqlite:///./quest.db"
    assert normalize_url("postgresql+psycopg://u@h/db") == "postgresql+psycopg://u@h/db"
