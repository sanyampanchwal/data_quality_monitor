# 📈 Dashboard Visualization Guide

The Autonomous Data Quality Monitor ships with a real-time Plotly Dash interface designed to emulate professional Tableu/PowerBI governance boards. 

Below is a breakdown of exactly what each chart calculates and how it helps data engineers diagnose pipeline health.

---

### 1. Executive Summary Cards (Top Row KPIs)
- **Overall Quality Score:** A weighted heuristic aggregate `0-100` score penalizing the dataset for missing nulls ($40\%$), statistical outliers ($30\%$), and schema boundary violations ($30\%$).
- **Total Drift Alerts:** The raw count of specific monthly distribution metrics that severely breached the acceptable KL Divergence threshold ($D_{KL} > 0.1$). 
- **Rows Processed:** Total throughput count of physical data rows successfully cleaned and analyzed.
- **Last Run Status:** Audit tracker parsing `PASS`/`WARN`/`FAIL` state directly from the orchestrator's exception logs.

---

### 2. Null Rate by Column (%)
* **Type:** Horizontal Bar Chart
* **Purpose:** Immediately highlights pipeline ingestion failure. When left-joins fail or mapping dictionaries break, missing `NaN` values skyrocket. This chart forces the worst offending data-gaps to the top, mapped against a red sequential color scale so engineers know exactly which database column needs investigation.

---

### 3. Outlier Count per Numeric Column (z > 3)
* **Type:** Vertical Bar Chart
* **Purpose:** Utilizes `scipy.stats.zscore` to track anomalies explicitly deviating more than 3 Standard Deviations from their population mean. 
* **Interpretation:** If `age` shows 10 outliers, it means 10 discrete rows contained ages so far outside the standard distribution (e.g., 125, 0) that they mathematically warrant human review.

---

### 4. Feature Drift Heatmap
* **Type:** Color-Scaled Heatmap Matrix (`px.imshow`)
* **Purpose:** Machine Learning Model Protection. Models break silently when incoming data distributions subtly shift away from training distributions.
* **Calculation:** Employs **KL Divergence**, comparing Probability Histograms mapped against an anchored `Jan-23` baseline month.
* **Interpretation:** Dark blue indicates a stable feature distribution. Bright yellow/orange squares indicate a massive mathematical shift in that specific feature during that specific month.

---

### 5. Daily Transaction Amount Trends with Anomalies
* **Type:** Time-Series Line Plot with Scatter Overlays
* **Purpose:** Real-time financial or volume failure tracking. 
* **Visualization:** Plots the daily mean average of the target tracking variable (in this case, `amount`). It overlay red scatter-plot markers exactly on the specific calendar days where the mathematical Z-Score of the *amount* breached a standard tolerance band. This instantly flags massive system downtime or massive fraudulent spikes.

---

### 6. Quality Score Trend Line (Audit Log)
* **Type:** Time-Series Audit Line graph
* **Purpose:** Macro-level timeline tracking. 
* **Visualization:** Reads directly from the `outputs/audit_history.csv` structured logs. It maps the aggregate Data Quality Score output over every single chronological run of the `main.py` pipeline script. It allows engineering leads to prove if absolute pipeline stability is decaying over months of time or aggressively improving.
