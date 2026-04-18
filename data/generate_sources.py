import pandas as pd
import numpy as np
import sqlite3
import json
import os
from pathlib import Path

def generate_sources():
    """Generates synthetic data sources: CSV, SQLite, and JSON."""
    np.random.seed(42)
    base_dir = Path(__file__).resolve().parent.parent
    sources_dir = base_dir / "data" / "sources"
    sources_dir.mkdir(parents=True, exist_ok=True)

    # SOURCE A — CSV
    n_csv = 3000
    customer_ids = np.arange(1, 4001)  # Shared pool
    
    amount = np.random.uniform(5, 5000, size=n_csv)
    # Inject 8% null values in amount
    null_idx = np.random.choice(n_csv, size=int(n_csv * 0.08), replace=False)
    amount[null_idx] = np.nan
    # Inject 50 rows with amount = -999 (outliers)
    outlier_idx = np.random.choice(np.setdiff1d(np.arange(n_csv), null_idx), size=50, replace=False)
    amount[outlier_idx] = -999.0

    category = np.random.choice(["Food", "Electronics", "Clothing", "Travel", "Healthcare"], size=n_csv)
    # Inject 30 rows with an invalid category 'UNKNOWN'
    invalid_cat_idx = np.random.choice(n_csv, size=30, replace=False)
    category[invalid_cat_idx] = "UNKNOWN"

    transaction_date = np.random.choice(pd.date_range("2023-01-01", "2023-10-31").astype(str), size=n_csv)
    
    region = np.random.choice(["North", "South", "East", "West"], size=n_csv)
    # Inject 5% null values in region
    null_reg_idx = np.random.choice(n_csv, size=int(n_csv * 0.05), replace=False)
    region = region.astype(object)
    region[null_reg_idx] = np.nan

    is_flagged = np.random.choice([0, 1], p=[0.95, 0.05], size=n_csv)

    csv_df = pd.DataFrame({
        "transaction_id": np.arange(1, n_csv + 1),
        "customer_id": np.random.choice(customer_ids, size=n_csv),
        "amount": amount,
        "category": category,
        "transaction_date": transaction_date,
        "region": region,
        "is_flagged": is_flagged
    })
    
    csv_path = sources_dir / "raw_csv.csv"
    try:
        csv_df.to_csv(csv_path, index=False)
        print(f"Generated CSV source with {len(csv_df)} rows.")
    except Exception as e:
        print(f"Error saving CSV: {e}")

    # SOURCE B — SQLite DB
    n_sql = 2000
    age = np.random.randint(18, 81, size=n_sql)
    # Inject 10 rows with age = 0 or age > 120
    age_outlier_idx = np.random.choice(n_sql, size=10, replace=False)
    age[age_outlier_idx] = np.random.choice([0, 125, 130])

    income = np.random.uniform(20000, 200000, size=n_sql)
    # Inject 6% null values in income
    income_null_idx = np.random.choice(n_sql, size=int(n_sql * 0.06), replace=False)
    income[income_null_idx] = np.nan

    credit_score = np.random.uniform(300, 850, size=n_sql)
    # Inject 15 rows with credit_score outside 300–850
    credit_outlier_idx = np.random.choice(n_sql, size=15, replace=False)
    credit_score[credit_outlier_idx] = np.random.choice([200, 900, 950], size=15)

    join_date = np.random.choice(pd.date_range("2020-01-01", "2023-01-01").astype(str), size=n_sql)
    churn = np.random.choice([0, 1], p=[0.8, 0.2], size=n_sql)

    sql_df = pd.DataFrame({
        "customer_id": np.random.choice(customer_ids, size=n_sql, replace=False), # Unique
        "age": age,
        "income": income,
        "credit_score": credit_score,
        "join_date": join_date,
        "churn": churn
    })

    db_path = sources_dir / "raw.db"
    try:
        conn = sqlite3.connect(db_path)
        sql_df.to_sql("customers", conn, if_exists="replace", index=False)
        conn.close()
        print(f"Generated SQLite source with {len(sql_df)} rows.")
    except Exception as e:
        print(f"Error saving SQLite DB: {e}")

    # SOURCE C — JSON (API)
    n_json = 1500
    support_tickets = np.random.randint(0, 21, size=n_json)
    
    avg_response_time_hrs = np.random.uniform(0.5, 72, size=n_json)
    # Inject 20 records with avg_response_time_hrs > 200
    resp_outlier_idx = np.random.choice(n_json, size=20, replace=False)
    avg_response_time_hrs[resp_outlier_idx] = np.random.uniform(201, 300, size=20)

    satisfaction_score = np.random.uniform(1, 10, size=n_json)
    # Inject 4% null values
    sat_null_idx = np.random.choice(n_json, size=int(n_json * 0.04), replace=False)
    satisfaction_score_list = satisfaction_score.tolist()
    for idx in sat_null_idx:
        satisfaction_score_list[idx] = None

    last_contact_date = np.random.choice(pd.date_range("2023-01-01", "2023-12-31").astype(str), size=n_json)
    escalated = np.random.choice([0, 1], p=[0.9, 0.1], size=n_json)

    json_data = []
    selected_customer_ids = np.random.choice(customer_ids, size=n_json, replace=False)
    for i in range(n_json):
        json_data.append({
            "customer_id": int(selected_customer_ids[i]),
            "support_tickets": int(support_tickets[i]),
            "avg_response_time_hrs": float(avg_response_time_hrs[i]),
            "satisfaction_score": satisfaction_score_list[i],
            "last_contact_date": str(last_contact_date[i]),
            "escalated": int(escalated[i])
        })

    json_path = sources_dir / "api_data.json"
    try:
        with open(json_path, "w") as f:
            json.dump(json_data, f, indent=4)
        print(f"Generated JSON source with {len(json_data)} records.")
    except Exception as e:
        print(f"Error saving JSON: {e}")

    print("✓ generate_sources.py completed successfully.")

if __name__ == "__main__":
    generate_sources()
