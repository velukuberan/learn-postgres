# Users Table Seeder

Generates fake rows for the `users` table in the `performance-postgres-testing`
Postgres container. It uses Postgres `COPY`, so a million rows take well under a minute.

## Prerequisites

- The `performance-postgres-testing` container is running (`docker compose up -d` from the parent folder).
- The `users` table exists in `perfdb`.
- `uv` is installed.

## Folder layout

```
performance-postgres-testing/
├── .env            # POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB
├── compose.yaml
└── seeder/
    ├── pyproject.toml
    ├── seed.py
    └── README.md
```

The script reads its credentials from `../.env`. Host and port default to
`127.0.0.1:5434`. To override them, add `POSTGRES_HOST` / `POSTGRES_PORT` to `.env`.

## Setup (once)

```bash
cd seeder
uv sync
```

## Usage

Pick one mode, either `--total` or `--rows`:

| Option | What it does |
|---|---|
| `--total N` | Fill the table **up to** N rows. It counts what's already there and inserts only the difference. |
| `--rows N` | Add **exactly** N rows, whatever is already in the table. |
| `--truncate` | Empty the table first. Combine it with either mode. |

### Examples

```bash
# Make sure the table has 2 million rows (inserts only what's missing)
uv run seed.py --total 2000000

# Add exactly 500k more rows
uv run seed.py --rows 500000

# Start fresh with 100k rows
uv run seed.py --truncate --total 100000

# Quick smoke test
uv run seed.py --truncate --total 1000

# Help
uv run seed.py --help
```

### How `--total` behaves

| Rows in table | `--total 2000000` inserts |
|---|---|
| 0 | 2,000,000 |
| 1,000,000 | 1,000,000 |
| 950,000 (after deleting 50k) | 1,050,000 |
| 2,000,000 or more | nothing ("Nothing to do") |

`--total` never deletes rows. To shrink the table, use `--truncate --total N`.

## Unique emails (automatic)

Emails look like `first.last.<n>@example.com`. Before inserting, the script finds the
highest `<n>` already in the table and continues from the next number. So:

- Re-running never creates duplicate emails.
- Deleted rows leave gaps in the numbers, which is harmless.
- Rows you inserted by hand with a different email format are ignored when finding `<n>`.

## Generated data

| Column | Values |
|---|---|
| `id` | random UUID v4 |
| `email` / `normalized_email` | unique, `normalized_email` is the lowercase form |
| `display_name` | Faker first + last name (from a pool of 5,000) |
| `job_title` | Faker job title, ~30% NULL |
| `status` | ~80% `active`, ~10% `pending`, ~10% `suspended` |
| `password_hash` | fake bcrypt-shaped string; NULL for `pending` (satisfies `ck_users_password_state`) |
| `password_reset_required` | always true for `pending`, ~5% for others |
| `system_role` | ~1% `administrator`, rest `user` |
| `created_at` | random within the last 3 years |
| `updated_at` | between `created_at` and now |
| `activated_at` | between `created_at` and `updated_at`; NULL for `pending` |

## Behaviour notes

- **One transaction:** if a run fails partway through, nothing is saved.
- **Speed:** about 17s per million rows on the first test run. The `count(*)` and
  max-counter lookups at the start add a second or two on large tables.
- **Disk:** roughly 300–350 MB per million rows, table plus indexes.

## Checking the result

```bash
docker exec -it performance-postgres-testing psql -U perf -d perfdb
```

```sql
SELECT
    count(*)                                        AS rows,
    pg_size_pretty(pg_table_size('users'))          AS table_size,
    pg_size_pretty(pg_indexes_size('users'))        AS indexes_size,
    pg_size_pretty(pg_total_relation_size('users')) AS total_size
FROM users;

-- Status distribution
SELECT status, count(*) FROM users GROUP BY status ORDER BY 2 DESC;
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `connection refused` | Container isn't running: `docker compose up -d` in the parent folder. |
| `relation "users" does not exist` | Run the `CREATE TABLE users` statement first. |
| `KeyError: 'POSTGRES_USER'` | `../.env` is missing or not next to `compose.yaml`. |
| `one of the arguments --total --rows is required` | Pass exactly one of the two. |
