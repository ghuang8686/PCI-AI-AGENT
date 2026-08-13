"""
Load a CSV file into the insurance_quotes PostgreSQL table.
Usage: python load_data.py your_file.csv
"""

import sys
import csv
import psycopg2
from psycopg2.extras import execute_values

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "poc_db",
    "user": "postgres",
    "password": "testpass",
}

# Columns that must be NULL when empty (non-text types)
NULLABLE_COLUMNS = {
    "week", "totalCostReport", "totalLead", "totalSale", "soldGWP",
    "weekQuoteCreated", "monthQuoteCreated", "yearQuoteCreated",
    "weekLeadSold", "monthLeadSold", "yearLeadSold", "policyEffectiveMonth",
    "periodStartDatetime", "jobCreateDatetime", "quoteUpdateDatetime",
    "originalQuoteCreateDate",
}

def coerce(col, val):
    """Convert empty strings to None for non-text columns."""
    if col in NULLABLE_COLUMNS and val == "":
        return None
    return val if val != "" else None if col in NULLABLE_COLUMNS else val

def load(csv_path: str):
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames
        print(f"Columns in CSV: {columns}")

        rows = [
            tuple(coerce(col, row[col]) for col in columns)
            for row in reader
        ]

    col_list = ", ".join(f'"{c}"' for c in columns)
    sql = f"INSERT INTO insurance_quotes ({col_list}) VALUES %s"

    execute_values(cur, sql, rows, page_size=500)
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM insurance_quotes;")
    count = cur.fetchone()[0]
    print(f"Done. {count} rows loaded into insurance_quotes.")

    conn.close()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python load_data.py <path_to_csv>")
        sys.exit(1)
    load(sys.argv[1])
