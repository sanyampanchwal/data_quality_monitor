import json
import uuid
from datetime import datetime, timezone
import pandas as pd
from pathlib import Path
import os

base_dir = Path(__file__).resolve().parent.parent
outputs_dir = base_dir / "outputs"

def create_audit_log(pipeline_stats, quality_report, drift_alerts):
    """Creates JSON audit log and appends history."""
    try:
        run_id = str(uuid.uuid4())
        timestamp = datetime.now(timezone.utc).isoformat()
        
        quality_score = quality_report.get('quality_score', 0)
        num_alerts = sum(1 for a in drift_alerts if a['alert'])
        
        if quality_score >= 75 and num_alerts <= 5:
            status = "PASS"
        elif quality_score >= 60:
            status = "WARN"
        else:
            status = "FAIL"
            
        # Format null rate summary
        null_rate_summary = {}
        for col, data in quality_report.get('null_report', {}).items():
            null_rate_summary[col] = data['null_pct']
            
        audit_data = {
            "run_id": run_id,
            "timestamp": timestamp,
            "pipeline": {
                "rows_before_cleaning": pipeline_stats.get('rows_before_cleaning', 0),
                "rows_after_cleaning": pipeline_stats.get('rows_after_cleaning', 0),
                "cleaning_stats": pipeline_stats.get('cleaning_stats', {})
            },
            "quality": {
                "overall_score": float(quality_score),
                "null_rate_summary": null_rate_summary,
                "outlier_summary": quality_report.get('outlier_report', {}),
                "schema_violations": quality_report.get('total_schema_violations', 0)
            },
            "drift": {
                "total_alerts": num_alerts,
                "alerts": drift_alerts
            },
            "status": status
        }
        
        log_path = outputs_dir / f"audit_log_{run_id}.json"
        with open(log_path, "w") as f:
            json.dump(audit_data, f, indent=4)
            
        # Append to history
        history_path = outputs_dir / "audit_history.csv"
        history_df = pd.DataFrame([{
            'run_id': run_id,
            'timestamp': timestamp,
            'quality_score': quality_score,
            'drift_alerts': num_alerts,
            'status': status
        }])
        
        if history_path.exists():
            history_df.to_csv(history_path, mode='a', header=False, index=False)
        else:
            history_df.to_csv(history_path, index=False)
            
        print("✓ audit_logger.py completed successfully.")
        return audit_data
    except Exception as e:
        print(f"Error creating audit log: {e}")
        raise

if __name__ == "__main__":
    # Test execution
    dummy_stats = {'rows_before_cleaning': 3000, 'rows_after_cleaning': 2800, 'cleaning_stats': {}}
    dummy_q = {'quality_score': 85, 'null_report': {}, 'outlier_report': {}, 'total_schema_violations': 0}
    dummy_d = []
    create_audit_log(dummy_stats, dummy_q, dummy_d)
