import pandas as pd
import numpy as np
import scipy.stats as stats
import json
from pathlib import Path

base_dir = Path(__file__).resolve().parent.parent
outputs_dir = base_dir / "outputs"

def load_cleaned_data():
    """Loads cleaned data."""
    try:
        return pd.read_csv(outputs_dir / "cleaned_data.csv")
    except Exception as e:
        print(f"Error loading cleaned data: {e}")
        raise

def null_rate_report(df):
    """Computes null count and null percentage for each column."""
    try:
        null_counts = df.isnull().sum()
        null_pcts = (null_counts / len(df)) * 100
        report = pd.DataFrame({'null_count': null_counts, 'null_pct': null_pcts})
        return report.sort_values(by='null_pct', ascending=False)
    except Exception as e:
        print(f"Error generating null rate report: {e}")
        raise

def zscore_outlier_report(df, threshold=3.0):
    """Computes z-score outliers for numeric columns."""
    try:
        outliers = {}
        for col in df.select_dtypes(include=[np.number]).columns:
            # Dropna for z-score calculation
            valid_data = df[col].dropna()
            if len(valid_data) == 0:
                continue
            z_scores = stats.zscore(valid_data)
            outlier_count = int(np.sum(np.abs(z_scores) > threshold))
            outliers[col] = outlier_count
        return outliers
    except Exception as e:
        print(f"Error generating outlier report: {e}")
        raise

def schema_validation_report(df):
    """Validates schema against expected rules."""
    try:
        schema = {
            'amount': {'dtype': 'float', 'min': 0, 'max': 5000},
            'age': {'dtype': 'float', 'min': 18, 'max': 80},
            'credit_score': {'dtype': 'float', 'min': 300, 'max': 850},
            'satisfaction_score': {'dtype': 'float', 'min': 1, 'max': 10},
            'avg_response_time_hrs': {'dtype': 'float', 'min': 0, 'max': 200}
        }
        
        report_data = []
        for col, rules in schema.items():
            if col not in df.columns:
                continue
            
            # Sub-select non-null data
            valid_data = df[col].dropna()
            if len(valid_data) == 0:
                continue
            
            actual_min = valid_data.min()
            actual_max = valid_data.max()
            
            min_violations = int(np.sum(valid_data < rules['min']))
            max_violations = int(np.sum(valid_data > rules['max']))
            
            report_data.append({
                'column': col,
                'expected_min': rules['min'],
                'actual_min': float(actual_min),
                'expected_max': rules['max'],
                'actual_max': float(actual_max),
                'min_violations': min_violations,
                'max_violations': max_violations,
                'total_violations': min_violations + max_violations
            })
            
        return pd.DataFrame(report_data)
    except Exception as e:
        print(f"Error generating schema report: {e}")
        raise

def overall_quality_score(df, null_report, outlier_report, schema_report):
    """Computes overall quality score 0-100."""
    try:
        avg_null_pct = null_report['null_pct'].mean()
        
        total_rows = len(df)
        total_outliers = sum(outlier_report.values())
        total_numeric_vals = df.select_dtypes(include=[np.number]).count().sum()
        total_outlier_pct = (total_outliers / total_numeric_vals) * 100 if total_numeric_vals > 0 else 0
        
        if not schema_report.empty:
            total_schema_violations = schema_report['total_violations'].sum()
        else:
            total_schema_violations = 0
            
        # denominator for schema violation pct is just rows * number of expected fields
        total_schema_checks = len(schema_report) * len(df)
        schema_violation_pct = (total_schema_violations / total_schema_checks) * 100 if total_schema_checks > 0 else 0
        
        score = 100 - (avg_null_pct * 0.4) - (total_outlier_pct * 0.3) - (schema_violation_pct * 0.3)
        score = max(0, min(100, score))
        
        breakdown = {
            'avg_null_pct': float(avg_null_pct),
            'total_outlier_pct': float(total_outlier_pct),
            'schema_violation_pct': float(schema_violation_pct)
        }
        return score, breakdown, total_schema_violations
    except Exception as e:
        print(f"Error computing quality score: {e}")
        raise

def run_profiler():
    """Runs all profiling steps and saves to JSON."""
    try:
        df = load_cleaned_data()
        null_report = null_rate_report(df)
        outliers = zscore_outlier_report(df)
        schema_report = schema_validation_report(df)
        
        score, breakdown, total_schema_violations = overall_quality_score(df, null_report, outliers, schema_report)
        
        final_report = {
            'null_report': null_report.to_dict(orient='index'),
            'outlier_report': outliers,
            'schema_report': schema_report.to_dict(orient='records'),
            'quality_score': score,
            'breakdown': breakdown,
            'total_schema_violations': int(total_schema_violations)
        }
        
        with open(outputs_dir / "quality_report.json", "w") as f:
            json.dump(final_report, f, indent=4)
            
        print(f"Overall Quality Score: {score:.2f}")
        print("✓ profiler.py completed successfully.")
        return final_report
    except Exception as e:
        print(f"Profiler failed: {e}")
        raise

if __name__ == "__main__":
    run_profiler()
