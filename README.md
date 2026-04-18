# 🚕 Autonomous Data Quality Monitor & Drift Governance

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://python.org)
[![Dash](https://img.shields.io/badge/Plotly-Dash-0088CC.svg)](https://dash.plotly.com/)
[![Pandas](https://img.shields.io/badge/Pandas-2.0%2B-150458.svg)](https://pandas.pydata.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A complete, end-to-end data engineering pipeline designed to autonomously ingest uncoordinated data systems, execute complex anomaly detection algorithms, validate schemas, strictly govern statistical drift using Kullback-Leibler (KL) Divergence, and output all findings to a real-time Plotly Dash governance board.

Currently built natively around the highly transactional **NYC TLC Yellow Taxi Trip Dataset**.

---

## ⚡ Features

1. **Synthetic Multi-Source Data Ingestion:**
   Rather than reading a single clean CSV, the system fragments authentic Parquet data into three siloed infrastructure mocks:
   * **CSV Data Lake:** Operational temporal records.
   * **SQLite Database:** Categorical reference data.
   * **Simulated JSON REST API:** Financial toll/fare records mimicking an external microservice.
2. **Automated ETL & Cleaning Pipeline:**
   Autonomously runs deep Left-Joins resolving isolated fragments via `trip_id`, parsing and enforcing strict domain-logic standards over negative revenues or invalid geo-boundaries.
3. **Statistical Outlier & Null Profiling:**
   Calculates global null percentage densities per column, applying strict Z-Score thresholding (`z > 3.0`) using `scipy.stats` to immediately identify mathematically suspicious behaviors.
4. **Temporal Drift Detection (KL Divergence):**
   Actively guards against structural ML feature degradation over time. The system organizes time-series records into discrete Daily windows, utilizing Probability Histograms to score systemic Distribution Shift drift between Baseline and Target distributions using KL divergence.
5. **Real-time Executive Dashboard:**
   Produces a beautifully styled (Bootstrap Darkly) Plotly dash application, displaying feature drift heatmaps, outlier severity mapping, and interactive KPI governance checks.

---

## 🚀 Quickstart & Installation

### 1. Requirements
Ensure you are using Python 3.10+ and have an S3-compatible downloader (like `curl`) available.

### 2. Download and Setup
Clone the directory, install the required packages, and download the raw NYC Taxi parquet file:

```bash
# Install dependencies
pip install -r requirements.txt

# Download the initial raw Parquet dataset (AWS S3)
curl -L -o data/sources/real_data.parquet "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2023-01.parquet"
```

### 3. Run the Autonomous Pipeline
Execute the root orchestrator. This triggers the data fragmentation, ETL steps, ML drift checks, schema validations, and audit logger simultaneously:

```bash
python main.py
```

*Expected output segment:*
```
┌────────────────────────────────────────────┐
│         DATA QUALITY PIPELINE SUMMARY      │
├─────────────────────────┬──────────────────┤
│ Rows (raw merged)       │ 100000           │
│ Rows (after cleaning)   │ 95666            │
│ Quality Score           │ 99.4 / 100       │
│ Drift Alerts Triggered  │ 128              │
│ Pipeline Status         │ WARN             │
└─────────────────────────┴──────────────────┘
```

### 4. Launch the Dashboard
With the models trained and reports saved to the `/outputs/` directory, spin up the front-end dashboard:

```bash
python dashboard/dashboard.py
```
View the dashboard locally at: **http://127.0.0.1:8050**

---

## 📁 Repository Structure
```text
data_quality_monitor/
├── main.py                       # Orchestrator
├── requirements.txt              # Pinned versions
├── data/
│   ├── generate_sources.py       # Source fragmentation tool
│   └── sources/                  # Raw file/DB/JSON storage
├── etl/
│   └── pipeline.py               # Joins and cleans
├── quality/
│   ├── profiler.py               # Handles nulls, z-scores, schemas
│   └── drift_detector.py         # KL Divergence modeling
├── reporting/
│   └── audit_logger.py           # UUID-based JSON run logs
├── dashboard/
│   └── dashboard.py              # Front-end Dash UI
└── outputs/                      # Final model outputs
```
