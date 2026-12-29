"""Stores build failures in PostgreSQL. Run this file to see the history.

The connection comes from the standard PostgreSQL variables:
PGHOST, PGUSER, PGPASSWORD and PGDATABASE.
"""
import psycopg

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS failures (
    id           SERIAL PRIMARY KEY,
    job          TEXT        NOT NULL,
    build_number INTEGER     NOT NULL,
    started_at   TIMESTAMPTZ NOT NULL,
    stage        TEXT        NOT NULL,
    category     TEXT        NOT NULL,
    evidence     TEXT[]      NOT NULL,
    suggestion   TEXT        NOT NULL,
    UNIQUE (job, build_number)
)
"""

# Analyzing the same build again updates its row instead of adding a copy.
SAVE = """
INSERT INTO failures (job, build_number, started_at, stage, category, evidence, suggestion)
VALUES (%s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (job, build_number) DO UPDATE SET
    started_at = EXCLUDED.started_at,
    stage      = EXCLUDED.stage,
    category   = EXCLUDED.category,
    evidence   = EXCLUDED.evidence,
    suggestion = EXCLUDED.suggestion
"""


def save(job, number, started, result):
    # The %s values are sent separately from the SQL, which prevents SQL injection.
    with psycopg.connect() as connection:
        connection.execute(CREATE_TABLE)
        connection.execute(SAVE, (job, number, started, result.stage, result.category,
                                  result.evidence, result.suggestion))


def saved_builds(job):
    """Returns the build numbers that are already stored for this job."""
    with psycopg.connect() as connection:
        connection.execute(CREATE_TABLE)
        rows = connection.execute("SELECT build_number FROM failures WHERE job = %s", (job,))
        return {row[0] for row in rows}


def show_history():
    with psycopg.connect() as connection:
        connection.execute(CREATE_TABLE)
        rows = connection.execute(
            "SELECT job, build_number, started_at, stage, category FROM failures "
            "ORDER BY started_at DESC LIMIT 20").fetchall()
        totals = connection.execute(
            "SELECT category, COUNT(*) FROM failures "
            "GROUP BY category ORDER BY COUNT(*) DESC, category").fetchall()

    print(f"{'Job':<15}{'Build':<7}{'Started (UTC)':<18}{'Stage':<15}Cause")
    for job, number, started, stage, category in rows:
        print(f"{job:<15}{number:<7}{started:%Y-%m-%d %H:%M}  {stage:<15}{category}")
    print("\nFailures by cause:")
    for category, count in totals:
        print(f"  {category}: {count}")


if __name__ == "__main__":
    show_history()
