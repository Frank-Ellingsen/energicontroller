import dash
from dash import dcc, html, callback, Output, Input
import plotly.express as px
import pandas as pd
import dash_bootstrap_components as dbc
import os
import sys

# Ensure the project root is in sys.path
root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if root_path not in sys.path:
    sys.path.insert(0, root_path)

# Import KPI calculation functions
# We use absolute imports assuming the app is run from the project root
from src.kpi_calculations import (
    get_kpi_planned_production_levels,
    get_kpi_plant_availability,
    get_kpi_hydropower_facility_performance
)

# Correct the DB path if necessary (Windows is case-insensitive, but consistency is good)
DB_PATH = "Data/energicontroller.db"

dash.register_page(__name__, path='/', name="COO Operational Report")

def layout():
    # Load KPIs
    planned_production_df = get_kpi_planned_production_levels(db_path=DB_PATH)
    plant_availability_df = get_kpi_plant_availability(db_path=DB_PATH)
    facility_performance_df = get_kpi_hydropower_facility_performance(db_path=DB_PATH)

    if planned_production_df.empty:
        return html.Div([dbc.Alert("No data found in database. Please run ETL pipeline.", color="danger")])

    # KPI 1: Planned Production Levels Graph
    fig_planned_production = px.bar(
        planned_production_df,
        x='date',
        y=['actual_production_mwh', 'forecast_production_mwh'],
        barmode='group',
        title='Daily Actual vs. Forecasted Production',
        labels={"value": "MWh", "variable": "Type", "date": "Date"},
        color_discrete_map={'actual_production_mwh': '#2c3e50', 'forecast_production_mwh': '#e67e22'}
    )
    fig_planned_production.update_layout(template="plotly_white")

    # KPI 2: Plant Availability Graph
    fig_plant_availability = px.bar(
        plant_availability_df,
        x='plant_id',
        y='availability_pct',
        title='Plant Availability %',
        labels={"availability_pct": "Availability (%)", "plant_id": "Plant"},
        color='availability_pct',
        color_continuous_scale='RdYlGn'
    )
    fig_plant_availability.update_layout(template="plotly_white")

    # KPI 3: Hydropower Facility Performance Graph
    fig_facility_performance = px.line(
        facility_performance_df,
        x='date',
        y='performance_pct',
        color='plant_id',
        title='Facility Performance Index Over Time',
        labels={"performance_pct": "Performance (%)", "date": "Date"}
    )
    fig_facility_performance.update_layout(template="plotly_white")

    return dbc.Container([
        dbc.Row([
            dbc.Col(html.H1("COO Operational Excellence Report", className="text-center my-4"), width=12)
        ]),
        
        dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H4("Production Deviation (MWh)", className="card-title"),
                    html.H2(f"{planned_production_df['deviation_mwh'].sum():.1f}", className="text-danger" if planned_production_df['deviation_mwh'].sum() < 0 else "text-success")
                ])
            ]), width=4),
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H4("Avg. Plant Availability", className="card-title"),
                    html.H2(f"{plant_availability_df['availability_pct'].mean():.1f}%", className="text-primary")
                ])
            ]), width=4),
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H4("System Efficiency Index", className="card-title"),
                    html.H2(f"{facility_performance_df['performance_pct'].mean():.1f}%", className="text-info")
                ])
            ]), width=4),
        ], className="mb-4"),

        dbc.Row([
            dbc.Col(dcc.Graph(figure=fig_planned_production), width=12, className="mb-4")
        ]),

        dbc.Row([
            dbc.Col(dcc.Graph(figure=fig_plant_availability), width=6),
            dbc.Col(dcc.Graph(figure=fig_facility_performance), width=6)
        ])
    ], fluid=True)
