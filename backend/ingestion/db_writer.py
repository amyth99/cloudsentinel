from sqlalchemy import text
from database import engine


def upsert_billing_records(records: list[dict]):
    if not records:
        print("No records to upsert")
        return
    
    upsert_sql = text("""
        INSERT INTO billing_records 
            (billing_date, provider, service_id, service_name, resource_group, region, actual_cost, currency)
        VALUES 
            (:billing_date, :provider, :service_id, :service_name, :resource_group, :region, :actual_cost, :currency)
        ON CONFLICT (billing_date, provider, service_id, resource_group, region) 
        DO NOTHING
    """)
    
    with engine.begin() as conn:
        conn.execute(upsert_sql, records)
        print(f"Upserted {len(records)} records (duplicates skipped)")