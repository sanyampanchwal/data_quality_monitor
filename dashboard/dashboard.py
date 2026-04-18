import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
import pandas as pd
import json
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

base_dir = Path(__file__).resolve().parent.parent
outputs_dir = base_dir / "outputs"

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.DARKLY])
app.title = "Data Quality Monitor"

def load_data():
    """Loads all output files for the dashboard."""
    try:
        df = pd.read_csv(outputs_dir / "cleaned_data.csv")
        df['transaction_date'] = pd.to_datetime(df['transaction_date'])
        
        drift_matrix = pd.read_csv(outputs_dir / "drift_matrix.csv").set_index('month')
        
        with open(outputs_dir / "quality_report.json", "r") as f:
            quality_report = json.load(f)
            
        with open(outputs_dir / "drift_alerts.json", "r") as f:
            drift_alerts = json.load(f)
            
        history_path = outputs_dir / "audit_history.csv"
        audit_history = pd.read_csv(history_path) if history_path.exists() else pd.DataFrame()
        
        return df, drift_matrix, quality_report, drift_alerts, audit_history
    except Exception as e:
        print(f"Waiting for pipeline outputs: {e}")
        return pd.DataFrame(), pd.DataFrame(), {}, [], pd.DataFrame()

df, drift_matrix, quality_report, drift_alerts, audit_history = load_data()

# Parse Quality Report
null_report = pd.DataFrame.from_dict(quality_report.get('null_report', {}), orient='index').reset_index()
if not null_report.empty:
    null_report.columns = ['column', 'null_count', 'null_pct']
outlier_report = quality_report.get('outlier_report', {})
schema_violations = quality_report.get('total_schema_violations', 0)
quality_score = quality_report.get('quality_score', 0)

# Dashboard Layout
app.layout = dbc.Container([
    # Top Bar
    dbc.Row([
        dbc.Col(html.H2("Data Quality Monitor", className="text-white mt-3"), width=8),
        dbc.Col(html.P("Autonomous drift detection & governance dashboard", className="text-muted mt-4"), width=4)
    ]),
    html.Hr(),
    
    # KPIs
    dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H5("Overall Quality Score", className="card-title"),
            html.H2(f"{quality_score:.1f}", className="text-primary")
        ]), color="dark", inverse=True)),
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H5("Total Drift Alerts", className="card-title"),
            html.H2(str(sum(1 for a in drift_alerts if a['alert'])) if drift_alerts else "0", className="text-warning")
        ]), color="dark", inverse=True)),
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H5("Rows Processed", className="card-title"),
            html.H2(str(len(df)) if not df.empty else "0", className="text-info")
        ]), color="dark", inverse=True)),
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H5("Last Run Status", className="card-title"),
            html.H2("N/A" if audit_history.empty else audit_history['status'].iloc[-1], 
                    className="text-success" if (not audit_history.empty and audit_history['status'].iloc[-1] == 'PASS') else "text-danger")
        ]), color="dark", inverse=True))
    ], className="mb-4"),
    
    # SECTION 1: Quality Profiling
    html.H4("Section 1: Quality Profiling"),
    dbc.Row([
        dbc.Col([
            dcc.Graph(
                figure=px.bar(null_report, x='null_pct', y='column', orientation='h', 
                             title="Null Rate by Column (%)",
                             color='null_pct', color_continuous_scale="Reds") if not null_report.empty else go.Figure().update_layout(title="No Null Data")
            )
        ], width=6),
        dbc.Col([
            dcc.Graph(
                figure=px.bar(x=list(outlier_report.keys()), y=list(outlier_report.values()),
                             title="Outlier Count per Numeric Column", labels={'x': 'Column', 'y': 'Count'},
                             color_discrete_sequence=['#17a2b8']) if outlier_report else go.Figure().update_layout(title="No Outlier Data")
            )
        ], width=6)
    ], className="mb-4"),
    
    # SECTION 2: Drift Detection
    html.H4("Section 2: Drift Detection (KL Divergence)"),
    dbc.Row([
        dbc.Col([
            dcc.Graph(
                figure=px.imshow(drift_matrix.T if not drift_matrix.empty else [[0]], 
                                title="Feature Drift Heatmap (Threshold=0.1)",
                                aspect="auto", color_continuous_scale="Viridis")
                .update_layout(coloraxis_colorbar=dict(title="KL Score")) if not drift_matrix.empty else go.Figure().update_layout(title="No Drift Matrix")
            )
        ], width=7),
        dbc.Col([
            html.H5("Drift Alerts Console"),
            dbc.Table.from_dataframe(
                pd.DataFrame([a for a in drift_alerts if a['alert']]) if any(a['alert'] for a in drift_alerts) else pd.DataFrame([{"Message": "No alerts"}]),
                striped=True, bordered=True, hover=True, color="dark"
            )
        ], width=5)
    ], className="mb-4"),
    
    # SECTION 3: Anomaly Trends
    html.H4("Section 3: Anomaly Trends"),
    dbc.Row([
        dbc.Col([
            dcc.Graph(id="anomaly-trend-chart")
        ], width=12)
    ], className="mb-4"),
    
    # SECTION 4: Audit History
    html.H4("Section 4: Audit Log Timeline"),
    dbc.Row([
        dbc.Col([
            dcc.Graph(
                figure=px.line(audit_history, x='timestamp', y='quality_score', 
                              title="Quality Score Trend Line", markers=True) if not audit_history.empty else go.Figure().update_layout(title="No Audit History")
            )
        ], width=12)
    ])
], fluid=True)

@app.callback(
    Output("anomaly-trend-chart", "figure"),
    Input("anomaly-trend-chart", "id") # Dummy input to trigger once
)
def update_trend_chart(_):
    if df.empty or 'amount' not in df.columns:
        return go.Figure()
        
    daily_avg = df.groupby('transaction_date')['amount'].mean().reset_index()
    # Simple z-score calculation on the aggregates
    mean_val = daily_avg['amount'].mean()
    std_val = daily_avg['amount'].std()
    
    if std_val == 0:
        daily_avg['z_score'] = 0
    else:
        daily_avg['z_score'] = (daily_avg['amount'] - mean_val) / std_val
        
    outliers = daily_avg[daily_avg['z_score'].abs() > 3.0]
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=daily_avg['transaction_date'], y=daily_avg['amount'], mode='lines', name='Avg Amount', line=dict(color='#8884d8')))
    fig.add_trace(go.Scatter(x=outliers['transaction_date'], y=outliers['amount'], mode='markers', name='Anomaly (>3 Z)', marker=dict(color='red', size=10)))
    
    fig.update_layout(title="Daily Transaction Amount Trends with Anomalies", template="plotly_dark")
    return fig

if __name__ == "__main__":
    print("Dashboard running at http://127.0.0.1:8050")
    app.run_server(debug=True, port=8050)
