import pandas as pd
import sqlite3
from src.etl_pipeline import DB_PATH, create_connection

def get_kpi_planned_production_levels(db_path=DB_PATH):
    """
    Calculates KPI for planned production levels by comparing actual vs. forecasted production.
    Returns a DataFrame with plant_id, timestamp, actual_production_mwh, forecast_production_mwh, and deviation.
    """
    conn = create_connection(db_path=db_path)
    if conn is None:
        return pd.DataFrame()

    query = """
    SELECT
        strftime('%Y-%m-%d', timestamp) as date,
        plant_id,
        SUM(production_mwh) as actual_production_mwh,
        SUM(forecast_production_mwh) as forecast_production_mwh
    FROM
        fact_energy_production
    GROUP BY
        date, plant_id
    ORDER BY
        date, plant_id;
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    if not df.empty:
        df = df.copy() # Ensure we have a proper copy to avoid setting on view
        df.loc[:, 'deviation_mwh'] = df['actual_production_mwh'] - df['forecast_production_mwh']
        df.loc[:, 'deviation_pct'] = (df['deviation_mwh'] / df['forecast_production_mwh']) * 100
    return df

def get_kpi_plant_availability(db_path=DB_PATH):
    """
    Calculates plant availability.
    This is a simplified proxy: (Total Actual Production / Total Installed Capacity) * Time Period.
    A more robust calculation would require downtime logs, but we'll use a proxy for now.
    Returns a DataFrame with plant_id, total_actual_production, total_theoretical_production, availability_pct.
    """
    conn = create_connection(db_path=db_path)
    if conn is None:
        return pd.DataFrame()

    # Get total installed capacity per plant
    capacity_query = """
    SELECT
        dp.plant_id,
        SUM(du.installed_capacity_mw) as total_installed_capacity_mw
    FROM
        dim_plant dp
    JOIN
        dim_unit du ON dp.plant_id = du.plant_id
    GROUP BY
        dp.plant_id;
    """
    capacity_df = pd.read_sql_query(capacity_query, conn)

    # Get total actual production per plant
    production_query = """
    SELECT
        plant_id,
        SUM(production_mwh) as total_actual_production_mwh,
        COUNT(DISTINCT strftime('%Y-%m-%d %H', timestamp)) as total_hours_recorded
    FROM
        fact_energy_production
    GROUP BY
        plant_id;
    """
    production_df = pd.read_sql_query(production_query, conn)
    conn.close()

    if capacity_df.empty or production_df.empty:
        return pd.DataFrame()

    merged_df = pd.merge(production_df, capacity_df, on='plant_id', how='left').copy()

    # Calculate theoretical maximum production (assuming continuous operation at max capacity)
    # This is a simplification. Real availability would factor in planned outages, maintenance, etc.
    # Here, we assume "total_hours_recorded" is the period of observation for which we calculate availability.
    merged_df.loc[:, 'theoretical_max_production_mwh'] = merged_df['total_installed_capacity_mw'] * merged_df['total_hours_recorded']

    merged_df.loc[:, 'availability_pct'] = (merged_df['total_actual_production_mwh'] / merged_df['theoretical_max_production_mwh']) * 100
    return merged_df

def get_kpi_hydropower_facility_performance(db_path=DB_PATH):
    """
    Calculates a proxy KPI for hydropower facility performance.
    Compares actual production against installed capacity over time.
    Returns a DataFrame with plant_id, date, average_production_mw, installed_capacity_mw, performance_pct.
    """
    conn = create_connection(db_path=db_path)
    if conn is None:
        return pd.DataFrame()

    query = """
    SELECT
        strftime('%Y-%m-%d', fep.timestamp) as date,
        fep.plant_id,
        SUM(fep.production_mwh) as daily_production_mwh,
        dp.capacity_mw as plant_installed_capacity_mw, -- Use plant's total capacity
        COUNT(DISTINCT strftime('%H', fep.timestamp)) as hours_recorded
    FROM
        fact_energy_production fep
    JOIN
        dim_plant dp ON fep.plant_id = dp.plant_id
    GROUP BY
        date, fep.plant_id
    ORDER BY
        date, fep.plant_id;
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    if not df.empty:
        df = df.copy()
        df.loc[:, 'average_production_mw'] = df['daily_production_mwh'] / df['hours_recorded']
        df.loc[:, 'performance_pct'] = (df['average_production_mw'] / df['plant_installed_capacity_mw']) * 100
    return df

def get_financial_kpis(db_path=DB_PATH):
    """
    Calculates Financial KPIs for the energy business.
    Returns a DataFrame with plant_id, total_revenue_eur, revenue_at_risk_eur, and capture_price_eur.
    """
    conn = create_connection(db_path=db_path)
    if conn is None:
        return pd.DataFrame()

    query = """
    SELECT
        plant_id,
        timestamp,
        production_mwh,
        forecast_production_mwh,
        price_eur_mwh
    FROM
        fact_energy_production
    WHERE
        price_eur_mwh IS NOT NULL;
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    if df.empty:
        return pd.DataFrame()

    df = df.copy()
    # Calculate daily/hourly revenue
    df.loc[:, 'revenue_eur'] = df['production_mwh'] * df['price_eur_mwh']
    
    # Calculate revenue at risk (Financial impact of deviation)
    # We use the absolute deviation times the price as a proxy for imbalance costs
    df.loc[:, 'deviation_mwh'] = df['production_mwh'] - df['forecast_production_mwh']
    df.loc[:, 'rev_at_risk_eur'] = df['deviation_mwh'] * df['price_eur_mwh']

    # Group by plant
    financial_summary = df.groupby('plant_id').agg({
        'revenue_eur': 'sum',
        'rev_at_risk_eur': 'sum',
        'production_mwh': 'sum'
    }).reset_index()

    # Capture Price = Total Revenue / Total Production
    financial_summary.loc[:, 'capture_price_eur'] = financial_summary['revenue_eur'] / financial_summary['production_mwh']
    
    return financial_summary

if __name__ == '__main__':
    print("--- Planned Production Levels KPI ---")
    planned_production_df = get_kpi_planned_production_levels(db_path=DB_PATH)
    print(planned_production_df.head())
    print("\n--- Plant Availability KPI ---")
    plant_availability_df = get_kpi_plant_availability(db_path=DB_PATH)
    print(plant_availability_df.head())
    print("\n--- Hydropower Facility Performance KPI ---")
    facility_performance_df = get_kpi_hydropower_facility_performance(db_path=DB_PATH)
    print(facility_performance_df.head())
    print("\n--- Financial KPIs ---")
    financial_kpis_df = get_financial_kpis(db_path=DB_PATH)
    print(financial_kpis_df.head())
