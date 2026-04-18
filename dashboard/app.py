import dash
from dash import dcc
from dash import html
import plotly.express as px
import pandas as pd

# Import KPI calculation functions
from src.kpi_calculations import (
    get_kpi_planned_production_levels,
    get_kpi_plant_availability,
    get_kpi_hydropower_facility_performance
)

# Initialize the Dash app
app = dash.Dash(__name__)

# --- Load KPIs ---
# These will be loaded once when the app starts. For a production environment
# with frequently updating data, this would typically involve a scheduled
# data refresh mechanism or a callback that reloads data at intervals.
planned_production_df = get_kpi_planned_production_levels()
plant_availability_df = get_kpi_plant_availability()
facility_performance_df = get_kpi_hydropower_facility_performance()

# --- Dashboard Layout ---
app.layout = html.Div(children=[
    html.H1(children='CFO Hydropower KPI Dashboard', style={'textAlign': 'center'}),

    html.Div(children='''
        Key Operational Metrics for Sira-Kvina.
    ''', style={'textAlign': 'center'}),

    html.Hr(), # Horizontal line for separation

    # KPI 1: Planned Production Levels
    html.H2("Planned Production Levels (Actual vs. Forecast)", style={'textAlign': 'center'}),
    html.Div(
        children=[
            dcc.Graph(
                id='planned-production-graph',
                figure={} # Placeholder for the figure
            )
        ]
    ),
    html.Hr(),

    # KPI 2: Plant Availability
    html.H2("Plant Availability", style={'textAlign': 'center'}),
    html.Div(
        children=[
            dcc.Graph(
                id='plant-availability-graph',
                figure={} # Placeholder for the figure
            )
        ]
    ),
    html.Hr(),

    # KPI 3: Hydropower Facility Performance
    html.H2("Hydropower Facility Performance", style={'textAlign': 'center'}),
    html.Div(
        children=[
            dcc.Graph(
                id='facility-performance-graph',
                figure={} # Placeholder for the figure
            )
        ]
    )
])

# --- Callbacks for Graph Updates (to be implemented) ---
# For now, we will directly assign figures if the data is small enough to load once.
# For larger datasets or interactive filters, callbacks would be essential.

# KPI 1: Planned Production Levels Graph
if not planned_production_df.empty:
    fig_planned_production = px.bar(
        planned_production_df,
        x='date',
        y=['actual_production_mwh', 'forecast_production_mwh'],
        barmode='group',
        title='Daily Actual vs. Forecasted Production by Plant',
        labels={
            "value": "Production MWh",
            "variable": "Type",
            "date": "Date"
        },
        color_discrete_map={
            'actual_production_mwh': 'blue',
            'forecast_production_mwh': 'orange'
        },
        hover_data={'deviation_mwh': ':.2f', 'deviation_pct': ':.2f'}
    )
    fig_planned_production.update_layout(xaxis_rangeslider_visible=True)
    app.layout.children[4].children[0].figure = fig_planned_production # Assign to the placeholder

# KPI 2: Plant Availability Graph
if not plant_availability_df.empty:
    fig_plant_availability = px.bar(
        plant_availability_df,
        x='plant_id',
        y='availability_pct',
        title='Plant Availability Percentage',
        labels={
            "availability_pct": "Availability (%)",
            "plant_id": "Plant ID"
        },
        color='plant_id' # Different color for each plant
    )
    app.layout.children[7].children[0].figure = fig_plant_availability

# KPI 3: Hydropower Facility Performance Graph
if not facility_performance_df.empty:
    fig_facility_performance = px.line(
        facility_performance_df,
        x='date',
        y='performance_pct',
        color='plant_id',
        title='Hydropower Facility Performance Over Time',
        labels={
            "performance_pct": "Performance (%)",
            "date": "Date",
            "plant_id": "Plant ID"
        }
    )
    fig_facility_performance.update_layout(xaxis_rangeslider_visible=True)
    app.layout.children[10].children[0].figure = fig_facility_performance


if __name__ == '__main__':
    app.run_server(debug=False)
