import os
import psycopg2

conn = psycopg2.connect(os.environ["DATABASE_URL"])
cur = conn.cursor()

cur.execute("SELECT MAX(billing_date) FROM anomalies")
print("Most recent anomaly billing_date:", cur.fetchone()[0])

cur.execute("SELECT MAX(detected_at) FROM anomalies")
print("Most recent detected_at:", cur.fetchone()[0])

cur.execute("SELECT COUNT(*) FROM anomalies")
print("Total anomalies:", cur.fetchone()[0])

cur.execute("SELECT MAX(billing_date) FROM billing_records")
print("Most recent raw billing_date:", cur.fetchone()[0])

conn.close()
