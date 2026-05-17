import os
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv("backend/.env")

DATABASE_URL = f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"

def load_to_db(df: pd.DataFrame):
    engine = create_engine(DATABASE_URL)
    
    # Save ground truth labels separately
    ground_truth = df[df['is_anomaly']][['billing_date', 'service_id', 'region', 'anomaly_type']].copy()
    os.makedirs("data", exist_ok=True)
    ground_truth.to_csv("data/ground_truth_labels.csv", index=False)
    print(f"Saved {len(ground_truth)} ground truth labels to data/ground_truth_labels.csv")
    
    # Drop ground-truth columns before inserting
    insert_df = df.drop(columns=['is_anomaly', 'anomaly_type'])
    
    # Convert to list of dicts for raw SQL insert
    records = insert_df.to_dict(orient='records')
    
    insert_sql = text("""
        INSERT INTO billing_records 
            (billing_date, provider, service_id, service_name, resource_group, region, actual_cost, currency)
        VALUES 
            (:billing_date, :provider, :service_id, :service_name, :resource_group, :region, :actual_cost, :currency)
    """)
    
    with engine.begin() as conn:
        for i in range(0, len(records), 1000):
            batch = records[i:i+1000]
            conn.execute(insert_sql, batch)
            print(f"Inserted batch {i//1000 + 1} ({len(batch)} records)")
    
    with engine.connect() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM billing_records")).scalar()
        print(f"billing_records now has {count} rows")


if __name__ == "__main__":
    from ml.synthetic_generator import generate_dataset
    df = generate_dataset()
    load_to_db(df)