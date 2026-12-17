"""Seed the users table with fake data using Postgres COPY.

Usage:
    uv run seed.py --total 2000000      # fill the table up to 2M rows
    uv run seed.py --rows 500000        # add exactly 500k rows
    uv run seed.py --truncate --total 100000
"""

import argparse
import os
import random
import string
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from faker import Faker

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"

POOL_SIZE = 5_000
PROGRESS_EVERY = 100_000
DATE_RANGE_SECONDS = 3 * 365 * 24 * 60 * 60
HASH_CHARS = string.ascii_letters + string.digits + "./"

COLUMNS = (
    "id", "email", "normalized_email", "display_name", "job_title",
    "password_hash", "password_reset_required", "status", "system_role",
    "created_at", "updated_at", "activated_at",
)

# Highest number used in emails like "first.last.<n>@example.com".
MAX_COUNTER_SQL = r"""
    SELECT COALESCE(MAX((substring(email FROM '\.(\d+)@'))::bigint), 0)
    FROM users
"""


def parse_args():
    parser = argparse.ArgumentParser(description="Seed the users table with fake data.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--total", type=int, help="Fill the table up to this many rows")
    mode.add_argument("--rows", type=int, help="Add exactly this many rows")
    parser.add_argument("--truncate", action="store_true", help="Empty the table before seeding")
    args = parser.parse_args()

    if (args.total is not None and args.total < 0) or (args.rows is not None and args.rows <= 0):
        parser.error("--total must be >= 0 and --rows must be > 0")
    return args


def connect():
    load_dotenv(ENV_PATH)
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.getenv("POSTGRES_PORT", "5434")),
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
    )


def build_pools():
    fake = Faker()
    names = [(fake.first_name(), fake.last_name()) for _ in range(POOL_SIZE)]
    titles = list({fake.job()[:100] for _ in range(POOL_SIZE)})
    return names, titles


def fake_bcrypt():
    return "$2b$12$" + "".join(random.choices(HASH_CHARS, k=53))


def pick_status():
    r = random.random()
    if r < 0.80:
        return "active"
    if r < 0.90:
        return "pending"
    return "suspended"


def generate_rows(start, count, names, titles, now):
    for i in range(start, start + count):
        first, last = random.choice(names)
        local_part = f"{first}.{last}".replace(" ", "").replace("'", "")
        email = f"{local_part}.{i}@example.com"
        status = pick_status()

        created_at = now - timedelta(seconds=random.randint(0, DATE_RANGE_SECONDS))
        updated_at = created_at + (now - created_at) * random.random()

        if status == "pending":
            password_hash = None
            reset_required = True
            activated_at = None
        else:
            password_hash = fake_bcrypt()
            reset_required = random.random() < 0.05
            activated_at = created_at + (updated_at - created_at) * random.random()

        yield (
            uuid.uuid4(),
            email,
            email.lower(),
            f"{first} {last}"[:150],
            None if random.random() < 0.30 else random.choice(titles),
            password_hash,
            reset_required,
            status,
            "administrator" if random.random() < 0.01 else "user",
            created_at,
            updated_at,
            activated_at,
        )


def main():
    args = parse_args()
    started = time.perf_counter()

    with connect() as conn, conn.cursor() as cur:
        if args.truncate:
            print("Truncating users table...")
            cur.execute("TRUNCATE users")

        cur.execute("SELECT count(*) FROM users")
        existing = cur.fetchone()[0]

        if args.total is not None:
            to_insert = args.total - existing
            if to_insert <= 0:
                print(f"Table already has {existing:,} rows (target {args.total:,}). Nothing to do.")
                return
        else:
            to_insert = args.rows

        cur.execute(MAX_COUNTER_SQL)
        start_at = cur.fetchone()[0] + 1

        print(f"Existing rows: {existing:,}")
        print(f"Inserting:     {to_insert:,} (email counter starts at {start_at:,})")

        print("Building name/title pools...")
        names, titles = build_pools()
        now = datetime.now(timezone.utc)

        copy_sql = f"COPY users ({', '.join(COLUMNS)}) FROM STDIN"
        rows = generate_rows(start_at, to_insert, names, titles, now)
        with cur.copy(copy_sql) as copy:
            for n, row in enumerate(rows, start=1):
                copy.write_row(row)
                if n % PROGRESS_EVERY == 0:
                    print(f"  {n:,} rows ({time.perf_counter() - started:.1f}s)")

    elapsed = time.perf_counter() - started
    print(f"Done: inserted {to_insert:,} rows in {elapsed:.1f}s. Table now has {existing + to_insert:,} rows.")


if __name__ == "__main__":
    main()
