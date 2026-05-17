import os
import json
from datetime import datetime, timedelta
from azure.identity import ClientSecretCredential
from azure.mgmt.costmanagement import CostManagementClient
from azure.mgmt.costmanagement.models import (
    QueryDefinition, QueryTimePeriod, QueryDataset,
    QueryAggregation, QueryGrouping
)
from dotenv import load_dotenv

load_dotenv()


def get_cost_client() -> CostManagementClient:
    credential = ClientSecretCredential(
        tenant_id=os.getenv("AZURE_TENANT_ID"),
        client_id=os.getenv("AZURE_CLIENT_ID"),
        client_secret=os.getenv("AZURE_CLIENT_SECRET"),
    )
    return CostManagementClient(credential)


def fetch_recent_costs(lookback_days: int = 2) -> list[dict]:
    """
    Pull billing data from Azure Cost Management API.
    lookback_days=2 gives a buffer for API lag (data appears 24-48h late).
    """
    client = get_cost_client()
    subscription_id = os.getenv("AZURE_SUBSCRIPTION_ID")
    scope = f"/subscriptions/{subscription_id}"
    
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=lookback_days)
    
    query = QueryDefinition(
        type="ActualCost",
        timeframe="Custom",
        time_period=QueryTimePeriod(
            from_property=datetime.combine(start_date, datetime.min.time()),
            to=datetime.combine(end_date, datetime.min.time()),
        ),
        dataset=QueryDataset(
            granularity="Daily",
            aggregation={
                "totalCost": QueryAggregation(name="Cost", function="Sum")
            },
            grouping=[
                QueryGrouping(type="Dimension", name="ServiceName"),
                QueryGrouping(type="Dimension", name="ResourceGroupName"),
                QueryGrouping(type="Dimension", name="ResourceLocation"),
            ],
        ),
    )
    
    try:
        result = client.query.usage(scope=scope, parameters=query)
    except Exception as e:
        print(f"Azure API error: {e}")
        return []
    
    # Parse the response into your billing_records schema
    records = []
    if result.rows:
        for row in result.rows:
            # Row format: [cost, date_int, service_name, resource_group, region, currency]
            # Exact order depends on your grouping — print one row first to verify
            cost = float(row[0])
            date_val = int(row[1])  # Format: 20250425
            service_name = row[2]
            resource_group = row[3]
            region = row[4]
            currency = row[5] if len(row) > 5 else "USD"
            
            billing_date = datetime.strptime(str(date_val), "%Y%m%d").date()
            
            records.append({
                "billing_date": billing_date,
                "provider": "azure",
                "service_id": service_name.lower().replace(" ", "-"),
                "service_name": service_name,
                "resource_group": resource_group,
                "region": region.lower(),
                "actual_cost": round(cost, 2),
                "currency": currency,
            })
    
    print(f"Fetched {len(records)} records from Azure Cost Management API")
    return records