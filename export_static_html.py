import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
from src.kpi_calculations import (
    get_kpi_planned_production_levels,
    get_kpi_plant_availability,
    get_kpi_hydropower_facility_performance,
    get_financial_kpis
)

# Correct the DB path
DB_PATH = "Data/energicontroller.db"

def export_coo_report():
    print("Exporting COO Report to index.html...")
    planned_production_df = get_kpi_planned_production_levels(db_path=DB_PATH)
    plant_availability_df = get_kpi_plant_availability(db_path=DB_PATH)
    facility_performance_df = get_kpi_hydropower_facility_performance(db_path=DB_PATH)

    # Figures
    fig1 = px.bar(planned_production_df, x='date', y=['actual_production_mwh', 'forecast_production_mwh'], 
                  barmode='group', title='Daily Actual vs. Forecasted Production')
    fig2 = px.bar(plant_availability_df, x='plant_id', y='availability_pct', title='Plant Availability %', color='availability_pct')
    fig3 = px.line(facility_performance_df, x='date', y='performance_pct', color='plant_id', title='Facility Performance Index')

    # Combine into a single HTML
    with open('index.html', 'w', encoding='utf-8') as f:
        f.write("<html><head><title>COO Operational Report</title>")
        f.write("<link rel='stylesheet' href='https://cdn.jsdelivr.net/npm/bootstrap@5.2.3/dist/css/bootstrap.min.css'>")
        f.write("</head><body>")
        f.write("<nav class='navbar navbar-expand-lg navbar-dark bg-primary mb-4'><div class='container'>")
        f.write("<a class='navbar-brand' href='#'>EnergiController Static</a>")
        f.write("<div class='navbar-nav'><a class='nav-link active' href='index.html'>COO Report</a>")
        f.write("<a class='nav-link' href='cfo_report.html'>CFO Report</a></div></div></nav>")
        f.write("<div class='container'>")
        f.write("<h1 class='my-4 text-center'>COO Operational Excellence Report</h1>")
        f.write("<div class='row'><div class='col-12'>")
        f.write(fig1.to_html(full_html=False, include_plotlyjs='cdn'))
        f.write("</div></div><div class='row'><div class='col-6'>")
        f.write(fig2.to_html(full_html=False, include_plotlyjs=False))
        f.write("</div><div class='col-6'>")
        f.write(fig3.to_html(full_html=False, include_plotlyjs=False))
        f.write("</div></div></div></body></html>")
    print("COO Report exported.")

def export_cfo_report():
    print("Exporting CFO Report to cfo_report.html...")
    financial_kpis_df = get_financial_kpis(db_path=DB_PATH)

    fig1 = px.treemap(financial_kpis_df, path=['plant_id'], values='revenue_eur', title='Revenue Distribution')
    fig2 = px.bar(financial_kpis_df, x='plant_id', y='rev_at_risk_eur', title='Imbalance Impact (€)', color='rev_at_risk_eur')
    
    avg_capture_price = financial_kpis_df['capture_price_eur'].mean()
    fig3 = go.Figure(go.Indicator(mode = "gauge+number", value = avg_capture_price, title = {'text': "Avg Capture Price"}))

    with open('cfo_report.html', 'w', encoding='utf-8') as f:
        f.write("<html><head><title>CFO Financial Report</title>")
        f.write("<link rel='stylesheet' href='https://cdn.jsdelivr.net/npm/bootstrap@5.2.3/dist/css/bootstrap.min.css'>")
        f.write("</head><body>")
        f.write("<nav class='navbar navbar-expand-lg navbar-dark bg-success mb-4'><div class='container'>")
        f.write("<a class='navbar-brand' href='#'>EnergiController Static</a>")
        f.write("<div class='navbar-nav'><a class='nav-link' href='index.html'>COO Report</a>")
        f.write("<a class='nav-link active' href='cfo_report.html'>CFO Report</a></div></div></nav>")
        f.write("<div class='container'>")
        f.write("<h1 class='my-4 text-center'>CFO Portfolio Financial Report</h1>")
        f.write("<div class='row'><div class='col-12'>")
        f.write(fig1.to_html(full_html=False, include_plotlyjs='cdn'))
        f.write("</div></div><div class='row'><div class='col-8'>")
        f.write(fig2.to_html(full_html=False, include_plotlyjs=False))
        f.write("</div><div class='col-4'>")
        f.write(fig3.to_html(full_html=False, include_plotlyjs=False))
        f.write("</div></div></div></body></html>")
    print("CFO Report exported.")

if __name__ == "__main__":
    export_coo_report()
    export_cfo_report()
