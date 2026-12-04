"""Owner-operated SQLite snapshots and non-destructive restore for fictional data."""
import argparse
import os
from pathlib import Path
import sqlite3
import tempfile

def snapshot(source, destination):
    source = Path(source).resolve(strict=True)
    destination = Path(destination).absolute()
    if not source.is_file():
        raise ValueError("Source must be a SQLite file")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Destination already exists; refusing overwrite")
    if not destination.parent.is_dir():
        raise ValueError("Destination parent directory must exist")
    # mkstemp creates a private staging file in the destination filesystem.
    fd, name = tempfile.mkstemp(prefix=".vg-snapshot-", dir=destination.parent)
    os.close(fd)
    staging = Path(name)
    try:
        src = sqlite3.connect(source.as_uri()+"?mode=ro", uri=True, timeout=10)
        try:
            dst = sqlite3.connect(staging)
            try:
                src.backup(dst, pages=256, sleep=.05)
                if dst.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise ValueError("Snapshot integrity check failed")
                dst.commit()
            finally:
                dst.close()
        finally:
            src.close()
        # Publish without overwriting even if another process created the target.
        os.link(staging, destination)
        return destination
    finally:
        staging.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["backup","restore"])
    parser.add_argument("source")
    parser.add_argument("destination", help="Must be a new path; never overwrite live storage")
    args = parser.parse_args()
    print(args.operation, "verified:", snapshot(args.source,args.destination))

if __name__ == "__main__":
    main()
