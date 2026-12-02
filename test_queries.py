import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB_PATH = HERE / "data.db"
QUERIES_PATH = HERE / "test_queries.sql"
MAX_ROWS_SHOWN = 10


QUERY_NAMES = [
    "Shelter occupancy (total pets vs. currently housed)",
    "Application counts by status per shelter",
    "Transfer history (pet, from, to, date, reason)",
    "Staff count by role per shelter",
    "Incoming vs. outgoing transfers per shelter",
]


CHECKS = [
    (
        "Every pet belongs to a real shelter",
        "SELECT p.ID FROM Pet p LEFT JOIN Shelter s ON p.Shelter_ID = s.ID WHERE s.ID IS NULL",
    ),
    (
        "Every application points to a real pet, adopter and shelter",
        """SELECT a.ID FROM Application a
           LEFT JOIN Pet p ON a.Pet_ID = p.ID
           LEFT JOIN Adopter ad ON a.Adopter_Email = ad.Email
           LEFT JOIN Shelter s ON a.Shelter_ID = s.ID
           WHERE p.ID IS NULL OR ad.Email IS NULL OR s.ID IS NULL""",
    ),
    (
        "Every adoption comes from an Approved application",
        """SELECT ado.Application_ID FROM Adoption ado
           LEFT JOIN Application a ON ado.Application_ID = a.ID
           WHERE a.ID IS NULL OR a.Status != 'Approved'""",
    ),
    (
        "Every Adopted pet has exactly one adoption",
        """SELECT p.ID FROM Pet p
           LEFT JOIN Application a ON a.Pet_ID = p.ID
           LEFT JOIN Adoption ado ON ado.Application_ID = a.ID
           WHERE p.AdoptionStatus = 'Adopted'
           GROUP BY p.ID HAVING COUNT(ado.Application_ID) != 1""",
    ),
    (
        "No pet that isn't Adopted has an adoption",
        """SELECT p.ID FROM Pet p
           JOIN Application a ON a.Pet_ID = p.ID
           JOIN Adoption ado ON ado.Application_ID = a.ID
           WHERE p.AdoptionStatus != 'Adopted'""",
    ),
    (
        "Adoption date is on or after the application date",
        """SELECT ado.Application_ID FROM Adoption ado
           JOIN Application a ON ado.Application_ID = a.ID
           WHERE ado.Date < a.Date""",
    ),
    (
        "Adoption fees are positive",
        "SELECT Application_ID FROM Adoption WHERE Fee <= 0",
    ),
    (
        "Medical records are signed by a staff member with the Vet role",
        """SELECT m.Pet_ID, m.Date FROM MedicalRecords m
           LEFT JOIN Staff st ON m.Vet_ID = st.ID
           WHERE st.ID IS NULL OR st.Role != 'Vet'""",
    ),
    (
        "No medical record is dated before the pet was taken in",
        """SELECT m.Pet_ID, m.Date FROM MedicalRecords m
           JOIN Pet p ON m.Pet_ID = p.ID
           WHERE m.Date < p.DateTakenIn""",
    ),
    (
        "Transfers go between two different shelters",
        "SELECT Pet_ID, Date FROM Transfer WHERE From_Shelter_ID = To_Shelter_ID",
    ),
    (
        "Pet statuses only use allowed values",
        "SELECT ID FROM Pet WHERE AdoptionStatus NOT IN ('Available', 'Pending', 'Adopted')",
    ),
    (
        "Application statuses only use allowed values",
        "SELECT ID FROM Application WHERE Status NOT IN ('Pending', 'Approved', 'Denied')",
    ),
]


OVER_CAPACITY_SQL = """
    SELECT s.Name, s.Capacity, COUNT(p.ID) AS Housed
    FROM Shelter s
    JOIN Pet p ON p.Shelter_ID = s.ID AND p.AdoptionStatus != 'Adopted'
    GROUP BY s.ID
    HAVING COUNT(p.ID) > s.Capacity
    ORDER BY Housed - s.Capacity DESC
"""


def split_queries(sql_text):
    return [q.strip() for q in sql_text.split(";") if q.strip()]


def print_table(columns, rows):
    limit = None if "--all" in sys.argv else MAX_ROWS_SHOWN
    shown = rows[:limit]
    widths = [len(c) for c in columns]
    for row in shown:
        for i, value in enumerate(row):
            widths[i] = max(widths[i], len(str(value)))
    line = "  ".join(c.ljust(w) for c, w in zip(columns, widths))
    print("    " + line)
    print("    " + "-" * len(line))
    for row in shown:
        print("    " + "  ".join(str(v).ljust(w) for v, w in zip(row, widths)))
    if len(rows) > len(shown):
        print(f"    ... ({len(rows) - len(shown)} more rows)")


def run_test_queries(conn, quiet):
    queries = split_queries(QUERIES_PATH.read_text())
    failures = 0
    print(f"== Test queries ({len(queries)} from {QUERIES_PATH.name}) ==")
    for i, sql in enumerate(queries):
        name = QUERY_NAMES[i] if i < len(QUERY_NAMES) else f"Query {i + 1}"
        try:
            cur = conn.execute(sql)
            rows = cur.fetchall()
            columns = [d[0] for d in cur.description]
        except sqlite3.Error as exc:
            print(f"[FAIL] {i + 1}. {name}: {exc}")
            failures += 1
            continue
        if not rows:
            print(f"[FAIL] {i + 1}. {name}: returned no rows")
            failures += 1
            continue
        print(f"[PASS] {i + 1}. {name} ({len(rows)} rows)")
        if not quiet:
            print_table(columns, rows)
            print()
    return failures


def run_checks(conn):
    failures = 0
    print(f"\n== Data checks ({len(CHECKS)}) ==")
    for name, sql in CHECKS:
        bad = conn.execute(sql).fetchall()
        if bad:
            print(f"[FAIL] {name}: {len(bad)} bad rows, e.g. {bad[:3]}")
            failures += 1
        else:
            print(f"[PASS] {name}")

    over = conn.execute(OVER_CAPACITY_SQL).fetchall()
    print(f"[INFO] Shelters over capacity (expected, see generate_data.py): {len(over)}")
    for name, capacity, housed in over:
        print(f"       {name}: {housed} housed / capacity {capacity}")
    return failures


def main():
    if not DB_PATH.exists():
        sys.exit(f"{DB_PATH} not found. Run `python3 generate_data.py` first.")
    quiet = "-q" in sys.argv
    with_checks = "--checks" in sys.argv
    conn = sqlite3.connect(DB_PATH)
    try:
        failures = run_test_queries(conn, quiet)
        if with_checks:
            failures += run_checks(conn)
    finally:
        conn.close()
    total = len(split_queries(QUERIES_PATH.read_text()))
    if with_checks:
        total += len(CHECKS)
    print(f"\n{total - failures}/{total} passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
