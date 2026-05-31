from database import engine
from sqlalchemy import text
with engine.connect() as conn:
    conn.execute(text("ALTER TABLE anomalies ALTER COLUMN llm_remediation TYPE TEXT USING llm_remediation::text"))
    conn.execute(text("ALTER TABLE anomalies ALTER COLUMN llm_explanation TYPE TEXT USING llm_explanation::text"))
    conn.commit()
    print("Done. Both columns are now TEXT.")