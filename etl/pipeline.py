import pandas as pd
import sqlite3
import json
from pathlib import Path
import os

base_dir = Path(__file__).resolve().parent.parent
data_dir = base_dir / "data" / "sources"
outputs_dir = base_dir / "outputs"

def load_csv():
    """Loads CSV source."""
    csv_path = data_dir / "raw_csv.csv"
    try:
        df = pd.read_csv(csv_path)
        return df
    except Exception as e:
        print(f"Error loading CSV: {e}")
        raise

def load_sql():
    """Loads SQLite source."""
    db_path = data_dir / "raw.db"
    try:
        conn = sqlite3.connect(db_path)
        df = pd.read_sql("SELECT * FROM customers", conn)
        conn.close()
        return df
    except Exception as e:
        print(f"Error loading SQLite DB: {e}")
        raise

def load_json():
    """Loads JSON source."""
    json_path = data_dir / "api_data.json"
    try:
        with open(json_path, "r") as f:
            data = json.load(f)
        return pd.DataFrame(data)
    except Exception as e:
        print(f"Error loading JSON: {e}")
        raise

def merge_sources():
    """Merges all three sources on customer_id with CSV as base."""
    outputs_dir.mkdir(parents=True, exist_ok=True)
    try:
        csv_df = load_csv()
        sql_df = load_sql()
        json_df = load_json()

        merged_df = csv_df.merge(sql_df, on="customer_id", how="left")
        merged_df = merged_df.merge(json_df, on="customer_id", how="left")
        
        merged_path = outputs_dir / "merged_data.csv"
        merged_df.to_csv(merged_path, index=False)
        return merged_df
    except Exception as e:
        print(f"Error merging sources: {e}")
        raise

def clean_data(df):
    """Cleans data based on business rules."""
    try:
        initial_len = len(df)
        stats = {}
        
        # Drop rows where amount is null
        valid_amount = df['amount'].notnull()
        df = df[valid_amount]
        stats['null_amount_removed'] = initial_len - len(df)
        curr_len = len(df)
        
        # Fill null region with 'Unknown'
        df.loc[:, 'region'] = df['region'].fillna('Unknown')
        
        # Remove rows where amount < 0
        valid_amount_val = df['amount'] >= 0
        df = df[valid_amount_val]
        stats['negative_amount_removed'] = curr_len - len(df)
        curr_len = len(df)
        
        # Remove rows where age == 0 or age > 120
        # Wait, if age is missing (due to left join), don't want to break if we just want clean valid ones
        invalid_age = (df['age'] == 0) | (df['age'] > 120)
        df = df[~invalid_age]
        stats['invalid_age_removed'] = curr_len - len(df)
        curr_len = len(df)
        
        # Remove rows where credit_score < 300 or credit_score > 850
        invalid_credit = (df['credit_score'] < 300) | (df['credit_score'] > 850)
        df = df[~invalid_credit]
        stats['invalid_credit_score_removed'] = curr_len - len(df)
        curr_len = len(df)
        
        # Fill null satisfaction_score with median
        median_sat = df['satisfaction_score'].median()
        df.loc[:, 'satisfaction_score'] = df['satisfaction_score'].fillna(median_sat)
        
        cleaned_path = outputs_dir / "cleaned_data.csv"
        df.to_csv(cleaned_path, index=False)
        
        return df, stats
    except Exception as e:
        print(f"Error cleaning data: {e}")
        raise

if __name__ == "__main__":
    try:
        merged_df = merge_sources()
        print(f"Merge shape: {merged_df.shape}")
        cleaned_df, cleaning_stats = clean_data(merged_df)
        print(f"Cleaned shape: {cleaned_df.shape}")
        print(f"Cleaning stats: {cleaning_stats}")
        print("✓ pipeline.py completed successfully.")
    except Exception as e:
        print(f"Pipeline execution failed: {e}")
