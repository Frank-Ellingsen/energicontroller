import dash
from dash import dcc, html, callback, Output, Input
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import dash_bootstrap_components as dbc
import os
import sys

# Ensure the project root is in sys.path
root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if root_path not in sys.path:
    sys.path.insert(0, root_path)

# Import KPI calculation functions
from src.kpi_calculations import (
    get_financial_kpis
)

# Correct the DB path
DB_PATH = "Data/energicontroller.db"

dash.register_page(__name__, path='/cfo', name="CFO Financial Report")

def layout():
    # Load Financial KPIs
    financial_kpis_df = get_financial_kpis(db_path=DB_PATH)

    if financial_kpis_df.empty:
        return html.Div([dbc.Alert("No financial data found. Check price data in database.", color="warning")])

    # Summary Metrics
    total_revenue = financial_kpis_df['revenue_eur'].sum()
    total_risk = financial_kpis_df['rev_at_risk_eur'].sum()
    avg_capture_price = financial_kpis_df['capture_price_eur'].mean()

    # Chart 1: Revenue Breakdown by Plant (Treemap)
    fig_treemap = px.treemap(
        financial_kpis_df,
        path=['plant_id'],
        values='revenue_eur',
        title='Revenue Distribution by Asset',
        color='revenue_eur',
        color_continuous_scale='Greens'
    )
    fig_treemap.update_layout(margin=dict(t=50, l=10, r=10, b=10))

    # Chart 2: Revenue at Risk by Plant (Bar)
    fig_risk = px.bar(
        financial_kpis_df,
        x='plant_id',
        y='rev_at_risk_eur',
        title='Imbalance Financial Impact (€)',
        labels={'rev_at_risk_eur': 'Impact', 'plant_id': 'Plant'},
        color='rev_at_risk_eur',
        color_continuous_scale='RdYlGn'
    )

    # Chart 3: Capture Price Gauge
    fig_gauge = go.Figure(go.Indicator(
        mode = "gauge+number+delta",
        value = avg_capture_price,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': "Avg Capture Price (€/MWh)", 'font': {'size': 20}},
        delta = {'reference': 50, 'increasing': {'color': "green"}},
        gauge = {
            'axis': {'range': [None, 100]},
            'bar': {'color': "#2c3e50"},
            'steps': [
                {'range': [0, 40], 'color': '#ff7675'},
                {'range': [40, 60], 'color': '#fdcb6e'},
                {'range': [60, 100], 'color': '#55efc4'}]
        }))
    fig_gauge.update_layout(height=300)

    return dbc.Container([
        dbc.Row([
            dbc.Col(html.H1("CFO Portfolio Financial Report", className="text-center my-4"), width=12)
        ]),

        dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardHeader("Total Portfolio Revenue"),
                dbc.CardBody([
                    html.H2(f"€{total_revenue / 1e6:.2f}M", className="text-success")
                ])
            ]), width=4),
            dbc.Col(dbc.Card([
                dbc.CardHeader("Net Imbalance Risk"),
                dbc.CardBody([
                    html.H2(f"€{total_risk / 1e3:.1f}k", className="text-danger" if total_risk < 0 else "text-success")
                ])
            ]), width=4),
            dbc.Col(dbc.Card([
                dbc.CardHeader("Capture Price Performance"),
                dbc.CardBody([
                    html.H2(f"€{avg_capture_price:.2f}", className="text-primary")
                ])
            ]), width=4),
        ], className="mb-4"),

        dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardBody([dcc.Graph(figure=fig_treemap)])
            ]), width=8),
            dbc.Col(dbc.Card([
                dbc.CardBody([dcc.Graph(figure=fig_gauge)])
            ]), width=4)
        ], className="mb-4"),

        dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardBody([dcc.Graph(figure=fig_risk)])
            ]), width=12)
        ])
    ], fluid=True)
