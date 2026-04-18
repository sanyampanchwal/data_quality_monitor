import pandas as pd
import numpy as np
import scipy.special
from pathlib import Path
import json

base_dir = Path(__file__).resolve().parent.parent
outputs_dir = base_dir / "outputs"

def load_cleaned_data():
    """Loads cleaned data."""
    try:
        return pd.read_csv(outputs_dir / "cleaned_data.csv", parse_dates=['transaction_date'])
    except Exception as e:
        print(f"Error loading cleaned data: {e}")
        raise

def compute_drift():
    """Computes KL divergence drift across time windows."""
    try:
        df = load_cleaned_data()
        
        # Temporal Windowing: Jan 2023 is reference
        df['month_yr'] = df['transaction_date'].dt.to_period('M')
        
        months = sorted(df['month_yr'].dropna().unique())
        if len(months) == 0:
            print("No valid transaction dates found.")
            return pd.DataFrame(), []
            
        reference_month = months[0]
        reference_data = df[df['month_yr'] == reference_month]
        
        numeric_cols = ['amount', 'age', 'income', 'credit_score', 'satisfaction_score', 'avg_response_time_hrs']
        
        results = []
        alerts = []
        
        for month in months[1:]: # Skip reference month
            target_data = df[df['month_yr'] == month]
            month_str = str(month)
            
            month_results = {'month': month_str}
            
            for col in numeric_cols:
                if col not in df.columns:
                    continue
                    
                ref_vals = reference_data[col].dropna()
                target_vals = target_data[col].dropna()
                
                if len(ref_vals) == 0 or len(target_vals) == 0:
                    month_results[col] = np.nan
                    continue
                    
                # 1. Bin data
                min_val = ref_vals.min()
                max_val = ref_vals.max()
                # Handle case where min_val == max_val
                if min_val == max_val:
                    max_val += 1e-5
                    
                bins = np.linspace(min_val, max_val, 21) # 20 equal-width bins
                
                # 2. Histogram (probability distribution)
                p_counts, _ = np.histogram(ref_vals, bins=bins)
                q_counts, _ = np.histogram(target_vals, bins=bins)
                
                p_prob = p_counts / len(ref_vals)
                q_prob = q_counts / len(target_vals)
                
                # 3. Add epsilon
                epsilon = 1e-10
                p_prob = p_prob + epsilon
                q_prob = q_prob + epsilon
                
                # Normalize again
                p_prob /= p_prob.sum()
                q_prob /= q_prob.sum()
                
                # 4. Compute KL divergence
                kl_div = np.sum(scipy.special.rel_entr(p_prob, q_prob))
                month_results[col] = kl_div
                
                is_alert = bool(kl_div > 0.1)
                alerts.append({
                    'month': month_str,
                    'feature': col,
                    'kl_score': float(kl_div),
                    'alert': is_alert
                })
                
            results.append(month_results)
            
        drift_matrix = pd.DataFrame(results).set_index('month') if results else pd.DataFrame()
        
        # Save matrix
        drift_matrix.to_csv(outputs_dir / "drift_matrix.csv")
        
        # Save alerts
        with open(outputs_dir / "drift_alerts.json", "w") as f:
            json.dump(alerts, f, indent=4)
            
        num_alerts = sum(1 for a in alerts if a['alert'])
        print(f"Triggered {num_alerts} drift alerts.")
        print("✓ drift_detector.py completed successfully.")
        
        return drift_matrix, alerts
    except Exception as e:
        print(f"Error computing drift: {e}")
        raise

if __name__ == "__main__":
    compute_drift()
