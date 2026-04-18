import sys
from pathlib import Path

# Add directories to path to ensure imports work correctly when run from root
base_dir = Path(__file__).resolve().parent
sys.path.append(str(base_dir))

from data.generate_sources import generate_sources
from etl.pipeline import merge_sources, clean_data
from quality.profiler import run_profiler
from quality.drift_detector import compute_drift
from reporting.audit_logger import create_audit_log

def main():
    try:
        # 1. Create directories
        print("1. Creating directories...")
        (base_dir / "outputs").mkdir(parents=True, exist_ok=True)
        (base_dir / "data" / "sources").mkdir(parents=True, exist_ok=True)
        
        # 2. Generate sources
        print("\n2. Generating synthetic sources...")
        generate_sources()
        
        # 3. ETL Pipeline
        print("\n3. Running ETL pipeline...")
        merged_df = merge_sources()
        rows_merged = len(merged_df)
        print(f"Merged {rows_merged} rows.")
        
        cleaned_df, cleaning_stats = clean_data(merged_df)
        rows_cleaned = len(cleaned_df)
        print(f"Cleaned {rows_cleaned} rows.")
        
        # 4. Profiler
        print("\n4. Running quality profiler...")
        quality_report = run_profiler()
        
        # 5. Drift Detector
        print("\n5. Running drift detector...")
        drift_matrix, drift_alerts = compute_drift()
        
        # 6. Audit Logger
        print("\n6. Running audit logger...")
        pipeline_stats = {
            'rows_before_cleaning': rows_merged,
            'rows_after_cleaning': rows_cleaned,
            'cleaning_stats': cleaning_stats
        }
        audit_log = create_audit_log(pipeline_stats, quality_report, drift_alerts)
        
        # 7. Summary Table
        status = audit_log.get('status', 'FAIL')
        quality_score = quality_report.get('quality_score', 0)
        num_alerts = sum(1 for a in drift_alerts if a['alert'])
        
        print("\n┌────────────────────────────────────────────┐")
        print("│         DATA QUALITY PIPELINE SUMMARY      │")
        print("├─────────────────────────┬──────────────────┤")
        print(f"│ Rows (raw merged)       │ {rows_merged:<16} │")
        print(f"│ Rows (after cleaning)   │ {rows_cleaned:<16} │")
        print(f"│ Quality Score           │ {quality_score:.1f} / 100{' ' * max(0, 7 - len(str(round(quality_score, 1))))}│")
        print(f"│ Drift Alerts Triggered  │ {num_alerts:<16} │")
        print(f"│ Pipeline Status         │ {status:<16} │")
        print("└─────────────────────────┴──────────────────┘")
        
        # 8. Instruction
        print("\nRun 'python dashboard/dashboard.py' to view the dashboard.")
        
    except Exception as e:
        print(f"\nPipeline failed with error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
