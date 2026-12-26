
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]

DB_PATH = BASE / "zippto_analytics.db"
SQL_PATH = BASE / "sql" / "analysis_queries.sql"

conn = sqlite3.connect(DB_PATH)

print("\nZIPPTO SQL ANALYSIS RESULTS")
print("==========================")

sql_text = SQL_PATH.read_text(encoding="utf-8")

# Execute each SQL statement separately
statement = ""
query_number = 0

for line in sql_text.splitlines():

    statement += line + "\n"

    if sqlite3.complete_statement(statement):

        if statement.strip():
            try:
                cursor = conn.execute(statement)

                if cursor.description:
                    query_number += 1

                    print(f"\nQUERY {query_number}")
                    print("-" * 50)

                    columns = [
                        description[0]
                        for description in cursor.description
                    ]

                    print(" | ".join(columns))

                    for row in cursor.fetchall():
                        print(row)

            except sqlite3.Error as error:
                print("\nSQL ERROR:")
                print(error)
                print("\nProblematic statement:")
                print(statement)
                break

        statement = ""

conn.close()

print("\nSQL execution completed.")
