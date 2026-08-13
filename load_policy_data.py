"""
Load a policies CSV file into a PostgreSQL table.
Usage: python load_policy_data.py <path_to_csv> [table_name]

Default table_name: insurance_policies
"""

import csv
import sys

import psycopg2
from psycopg2.extras import execute_values

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "poc_db",
    "user": "postgres",
    "password": "testpass",
}

DEFAULT_TABLE = "insurance_policies"

# Columns that should become NULL when the CSV field is empty.
NULLABLE_COLUMNS = {
    "transactionDatetime",
    "transactionDate",
    "termEffectiveDate",
    "termExpiryDate",
    "episodeEffectiveDate",
    "writtenPremiumAmount",
    "loyaltyDate",
}


def coerce(col: str, val: str):
    """Convert empty strings to None for nullable fields."""
    if val == "" and col in NULLABLE_COLUMNS:
        return None
    return val


def load(csv_path: str, table_name: str):
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames
        if not columns:
            raise ValueError("CSV has no header row")

        print(f"Columns in CSV: {columns}")

        rows = [
            tuple(coerce(col, row[col]) for col in columns)
            for row in reader
        ]

    if not rows:
        print("No data rows found. Nothing loaded.")
        conn.close()
        return

    col_list = ", ".join(f'"{c}"' for c in columns)
    sql = f"INSERT INTO {table_name} ({col_list}) VALUES %s"

    execute_values(cur, sql, rows, page_size=500)
    conn.commit()

    cur.execute(f"SELECT COUNT(*) FROM {table_name};")
    count = cur.fetchone()[0]
    print(f"Done. {count} rows loaded into {table_name}.")

    conn.close()


if __name__ == "__main__":
    if len(sys.argv) not in {2, 3}:
        print("Usage: python load_policy_data.py <path_to_csv> [table_name]")
        sys.exit(1)

    csv_file = sys.argv[1]
    table = sys.argv[2] if len(sys.argv) == 3 else DEFAULT_TABLE
    load(csv_file, table)
