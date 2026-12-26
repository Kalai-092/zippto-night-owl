
import sqlite3
import pandas as pd
from pathlib import Path

# Project paths
BASE = Path(__file__).resolve().parents[1]
DB_PATH = BASE / "zippto_analytics.db"

# Connect to SQLite
conn = sqlite3.connect(DB_PATH)

# Define datasets and their SQLite table names
datasets = {
    "cleaned/clean_orders.csv": "clean_orders",
    "cleaned/clean_refunds.csv": "clean_refunds",
    "raw/orders.csv": "raw_orders",
    "raw/experiment_assignment.csv": "experiment_assignment",
    "raw/cost_rider_by_hour.csv": "rider_cost_by_hour"
}

print("\nSQLITE DATA IMPORT")
print("------------------")

# Import each CSV
for file_path, table_name in datasets.items():

    full_path = BASE / "data" / file_path

    df = pd.read_csv(full_path)

    df.to_sql(
        table_name,
        conn,
        if_exists="replace",
        index=False
    )

    print(f"{table_name}: {len(df):,} rows imported")

# Verify tables
print("\nDATABASE TABLES")
print("---------------")

tables = pd.read_sql_query(
    "SELECT name FROM sqlite_master WHERE type='table'",
    conn
)

print(tables.to_string(index=False))

conn.close()

print("\nSQLite database created successfully!")
print(DB_PATH)
