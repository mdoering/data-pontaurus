"""Connection settings. Override with PONTAURUS_DSN."""
import os
import psycopg

DSN = os.environ.get("PONTAURUS_DSN", "host=localhost dbname=pontaurus")


def connect(**kw):
    return psycopg.connect(DSN, **kw)
