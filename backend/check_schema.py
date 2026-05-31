from database import engine
from sqlalchemy import text
with engine.connect() as conn:
    rows = conn.execute(text("""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = 'anomalies'
        ORDER BY ordinal_position
    """)).fetchall()
    for r in rows:
        print(r[0], '->', r[1])