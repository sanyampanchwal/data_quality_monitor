# Autonomous Data Quality Monitor: Project Deep Dive

This document outlines the theoretical concepts, algorithmic decisions, and architectural framework behind the **Autonomous Data Quality Monitor** system.

---

## 1. Architectural Philosophy

The objective behind this software is to simulate a highly realistic, enterprise-grade Data Engineering & ML Governance pipeline. In the real world, data rarely lives in one central, perfectly clean `.csv` file. It spans databases, legacy file lakes, and third-party API services.

To simulate this challenge accurately, the pipeline begins with `generate_sources.py`. It imports raw NYC Taxi Parquet data and actively shatters it across three distinct infrastructures:
* **The Ops Lake (CSV):** Holds the raw time-series movement data (pickups, dropoffs, distances).
* **The Auth/Mapping Database (SQLite):** Holds the categorical dictionaries representing Rate Codes and internal location IDs. 
* **The Billing Service (JSON API):** Holds toll and fare financials, simulating an external billing microservice capable of experiencing 'timeouts' (injected nulls) or system errors (injected massive monetary outliers).

---

## 2. The ETL Subsystem (`etl/pipeline.py`)

The ETL script acts as the aggregation node. It must pull the disjointed fragments from disk, memory, and database, and fuse them.
* **Extraction:** Connects sequentially to `sqlite3`, native `.csv`, and parsed JSON.
* **Transformation:** Fuses the schema via strict `LEFT JOIN` rules keyed around `trip_id`. 
* **Cleaning:** Once memory is merged natively within Pandas, the cleaning rules discard explicit logic faults (e.g. A transaction without a total amount value, negative distances traversed, or >6 unknown passenger occupants in a sedan). 

The output is isolated as `cleaned_data.csv` ensuring that all subsequent analytical passes aren't computationally re-calculating the transformations.

---

## 3. Heuristic Profiling (`quality/profiler.py`)

Before advanced statistics can be evaluated, basic rule-based governance bounds must be validated. We evaluate three exact heuristic variables:

1. **Null Saturation:** Determines the absolute missing-value density across feature rows.
2. **Standard Deviation (Z-Scores):** The project analyzes feature outliers blindly. Using `scipy.stats.zscore`, we calculate the standard deviation space of variables like `trip_distance` and flag anomalies floating higher than `z > 3.0` (three standard deviations from the population mean).
3. **Schema Violation Engine:** Validates that financial variables did not exceed physically possible limits. The rules engine validates minimum checks:
   - `total_amount` must stay locked between `0` and `1500`.
   - `tip_amount` between `0` and `300`.

A mathematical algorithm consolidates these violations, penalizing the schema aggressively to derive an absolute `0-100` Data Quality Score benchmark.

---

## 4. KL Divergence & Drift Detection (`quality/drift_detector.py`)

This is the most advanced sector of the pipeline. **Data Drift** occurs when the statistical properties of a target variable change unexpectedly over time, thereby silently breaking downstream Machine Learning models.

We deploy **Kullback-Leibler (KL) Divergence**, a measure from Information Theory of how one probability distribution differs from a secondary, reference distribution.

### How it works natively:
1. **Windowing Strategy:** The pipeline partitions the dataframe out by physical day via `transaction_date.dt.to_period('D')`.
2. **Baseline Selection:** The first day in the dataset (`Jan 1, 2023`) is mapped eternally as the Baseline Distribution $P$.
3. **Probability Bins:** All continuous target features (`fare_amount`, `tip_amount`) are chopped iteratively across 20 uniform distribution buckets.
4. **Formulation:** For each subsequent Target Day window ($Q$), the script compares the histograms calculating: 
   $$D_{KL}(P \parallel Q) = \sum P(i) \log \left( \frac{P(i)}{Q(i)} \right)$$
5. **Epsilon Smoothing:** To prevent division-by-zero crashes on days where zero tips occurred inside bucket #4, `1e-10` is softly injected across the bin distributions.
6. **Governance Limits:** An internal governor triggers high priority alerts instantly if $D_{KL} > 0.1$. 

---

## 5. UI Reporting Component (`dashboard/dashboard.py`)

Rather than relying purely on terminal outputs, all `.json` evaluations parameterizing scores, null percentages, and boolean drift matrices feed directly into a Python Flask-backed Plotly Dash UI.

The dashboard natively ingests the audit logs allowing:
* **KL Divergence Matrices:** Displayed elegantly utilizing color-scaled `px.imshow()` heatmaps mapping daily decay trajectories.
* **Scatter Overlays:** The `total_amount` anomalies triggered via Z-scores are visually mapped directly on top of the average trend-lines.

The state is non-blocking, meaning the pipeline can be executed asynchronously while the UI auto-updates without requiring restarts.
