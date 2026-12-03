"""Opt-in durable synthetic workspace storage. Single application worker only."""
import json
import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

class Store:
    def __init__(self, target):
        self.target=target
        self.postgres=target.startswith(("postgresql://","postgres://"))
        self.marker="%s" if self.postgres else "?"
        with self.connect() as c:
            c.execute("CREATE TABLE IF NOT EXISTS live_workspaces (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    @contextmanager
    def connect(self):
        if self.postgres:
            import psycopg
            with psycopg.connect(self.target,connect_timeout=5) as c:
                yield c
        else:
            Path(self.target).parent.mkdir(parents=True,exist_ok=True)
            c=sqlite3.connect(self.target,timeout=5)
            try:
                with c:
                    yield c
            finally:
                c.close()
    def load(self,key):
        with self.connect() as c:
            row=c.execute("SELECT payload FROM live_workspaces WHERE id="+self.marker,(key,)).fetchone()
            return json.loads(row[0]) if row else None
    def save(self,key,payload):
        blob=json.dumps(payload,allow_nan=False,separators=(",",":"))
        if len(blob)>8_000_000:
            raise ValueError("Workspace exceeds storage limit")
        with self.connect() as c:
            if c.execute("SELECT COUNT(*) FROM live_workspaces").fetchone()[0]>=128 and not c.execute("SELECT id FROM live_workspaces WHERE id="+self.marker,(key,)).fetchone():
                raise ValueError("Persistent workspace capacity reached")
            c.execute("INSERT INTO live_workspaces(id,payload) VALUES ("+self.marker+","+self.marker+") ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",(key,blob))
    def delete(self,key):
        with self.connect() as c:
            c.execute("DELETE FROM live_workspaces WHERE id="+self.marker,(key,))
    @property
    def label(self):
        return "PostgreSQL checkpoint storage" if self.postgres else "SQLite checkpoint storage"

def configured_store():
    target=os.environ.get("VG_LIVE_DATABASE_URL") or os.environ.get("VG_LIVE_SQLITE")
    return Store(target) if target else None
