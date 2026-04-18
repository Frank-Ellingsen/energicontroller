import dash
from dash import dcc
from dash import html
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

# Import KPI calculation functions
from src.kpi_calculations import (
    get_financial_kpis
)

# Initialize the Dash app
app = dash.Dash(__name__)

# --- Load Financial KPIs ---
financial_kpis_df = get_financial_kpis()

# --- Dashboard Layout ---
app.layout = html.Div(style={'backgroundColor': '#f9f9f9', 'fontFamily': 'Arial, sans-serif'}, children=[
    html.Div(style={'backgroundColor': '#2c3e50', 'padding': '20px', 'color': 'white', 'marginBottom': '20px'}, children=[
        html.H1(children='Energy Portfolio Financial Dashboard', style={'textAlign': 'center', 'margin': '0'}),
        html.P(children='Financial Performance and Revenue Analytics', style={'textAlign': 'center', 'opacity': '0.8'})
    ]),

    html.Div(style={'display': 'flex', 'justifyContent': 'space-around', 'padding': '20px'}, children=[
        # Summary Card 1: Total Revenue
        html.Div(style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '10px', 'boxShadow': '0 4px 8px rgba(0,0,0,0.1)', 'width': '30%', 'textAlign': 'center'}, children=[
            html.H3("Total Portfolio Revenue", style={'color': '#7f8c8d', 'fontSize': '16px'}),
            html.H2(f"€{financial_kpis_df['revenue_eur'].sum() / 1e6:.2f}M", style={'color': '#27ae60', 'fontSize': '32px'})
        ]),
        # Summary Card 2: Total Revenue at Risk
        html.Div(style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '10px', 'boxShadow': '0 4px 8px rgba(0,0,0,0.1)', 'width': '30%', 'textAlign': 'center'}, children=[
            html.H3("Net Imbalance Impact (At Risk)", style={'color': '#7f8c8d', 'fontSize': '16px'}),
            html.H2(f"€{financial_kpis_df['rev_at_risk_eur'].sum() / 1e6:.2f}M", style={'color': '#e74c3c', 'fontSize': '32px'})
        ]),
        # Summary Card 3: Avg Capture Price
        html.Div(style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '10px', 'boxShadow': '0 4px 8px rgba(0,0,0,0.1)', 'width': '30%', 'textAlign': 'center'}, children=[
            html.H3("Avg Portfolio Capture Price", style={'color': '#7f8c8d', 'fontSize': '16px'}),
            html.H2(f"€{financial_kpis_df['capture_price_eur'].mean():.2f}/MWh", style={'color': '#2980b9', 'fontSize': '32px'})
        ])
    ]),

    html.Div(style={'display': 'flex', 'flexWrap': 'wrap', 'justifyContent': 'center', 'padding': '20px'}, children=[
        # Chart 1: Revenue Breakdown by Plant (Treemap)
        html.Div(style={'width': '45%', 'padding': '10px'}, children=[
            html.Div(style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '10px', 'boxShadow': '0 4px 8px rgba(0,0,0,0.1)'}, children=[
                html.H3("Revenue Distribution by Asset", style={'textAlign': 'center', 'color': '#34495e'}),
                dcc.Graph(id='revenue-treemap')
            ])
        ]),
        # Chart 2: Revenue at Risk by Plant (Bar)
        html.Div(style={'width': '45%', 'padding': '10px'}, children=[
            html.Div(style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '10px', 'boxShadow': '0 4px 8px rgba(0,0,0,0.1)'}, children=[
                html.H3("Imbalance Financial Impact per Plant", style={'textAlign': 'center', 'color': '#34495e'}),
                dcc.Graph(id='risk-bar-chart')
            ])
        ]),
        # Chart 3: Capture Price Comparison
        html.Div(style={'width': '92%', 'padding': '10px'}, children=[
            html.Div(style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '10px', 'boxShadow': '0 4px 8px rgba(0,0,0,0.1)'}, children=[
                html.H3("Capture Price vs Operational Target (€50/MWh)", style={'textAlign': 'center', 'color': '#34495e'}),
                dcc.Graph(id='capture-price-gauge')
            ])
        ])
    ])
])

# --- Generate Figures ---

# Treemap for Revenue
fig_treemap = px.treemap(
    financial_kpis_df,
    path=['plant_id'],
    values='revenue_eur',
    title='Total Revenue per Plant',
    color='revenue_eur',
    color_continuous_scale='Greens'
)
app.layout.children[2].children[0].children[0].children[1].figure = fig_treemap

# Bar Chart for Revenue at Risk
fig_risk = px.bar(
    financial_kpis_df,
    x='plant_id',
    y='rev_at_risk_eur',
    title='Net Gain/Loss from Forecast Deviation',
    labels={'rev_at_risk_eur': 'Financial Impact (€)', 'plant_id': 'Plant ID'},
    color='rev_at_risk_eur',
    color_continuous_scale='RdYlGn'
)
app.layout.children[2].children[1].children[0].children[1].figure = fig_risk

# Gauge Chart for Capture Price (Portfolio Average)
avg_capture_price = financial_kpis_df['capture_price_eur'].mean()
fig_gauge = go.Figure(go.Indicator(
    mode = "gauge+number+delta",
    value = avg_capture_price,
    domain = {'x': [0, 1], 'y': [0, 1]},
    title = {'text': "Portfolio Capture Price (€/MWh)", 'font': {'size': 24}},
    delta = {'reference': 50, 'increasing': {'color': "green"}},
    gauge = {
        'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "darkblue"},
        'bar': {'color': "darkblue"},
        'bgcolor': "white",
        'borderwidth': 2,
        'bordercolor': "gray",
        'steps': [
            {'range': [0, 40], 'color': 'red'},
            {'range': [40, 60], 'color': 'yellow'},
            {'range': [60, 100], 'color': 'green'}],
        'threshold': {
            'line': {'color': "red", 'width': 4},
            'thickness': 0.75,
            'value': 90}}))

app.layout.children[2].children[2].children[0].children[1].figure = fig_gauge

if __name__ == '__main__':
    app.run_server(port=8051, debug=False)
