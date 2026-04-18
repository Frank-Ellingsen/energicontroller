import pandas as pd
import sqlite3
import pytest
import os
from src.etl_pipeline import (
    create_connection, create_tables, process_and_load_data,
    DATA_RAW_PATH, DB_PATH
)
from src.kpi_calculations import (
    get_kpi_planned_production_levels,
    get_kpi_plant_availability,
    get_kpi_hydropower_facility_performance
)

# Define a temporary database path for testing
TEST_DB_PATH = "data/test_energicontroller_kpi.db"

# Fixture to set up a clean database for KPI tests, with dummy data loaded
@pytest.fixture
def populated_test_db(tmp_path):
    # Ensure the test data directory exists
    os.makedirs(os.path.dirname(TEST_DB_PATH), exist_ok=True)
    # Remove existing test DB if it exists
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)
    
    # Temporarily override DB_PATH and DATA_RAW_PATH for testing
    original_db_path = DB_PATH
    original_data_raw_path = DATA_RAW_PATH
    globals()['DB_PATH'] = TEST_DB_PATH
    
    # Create dummy data within a temporary directory for raw CSVs
    dummy_data_path = tmp_path / original_data_raw_path # Use original DATA_RAW_PATH for consistency
    dummy_data_path.mkdir(parents=True, exist_ok=True)

    # owner_raw.csv
    owner_content = """OwnerKey,owner_id,owner_name,org_nummer,hovedkontor
1,AGDER,Agder Energi AS,987654321,Kristiansand
2,STATKRAFT,Statkraft AS,916585232,Oslo
"""
    (dummy_data_path / "owner_raw.csv").write_text(owner_content)

    # plant_raw.csv
    plant_content = """PlantKey,plant_id,plant_name,koordinat_lat,koordinat_lon,total_effekt_MW,eier_hovedaksjonaer
    1,TON1,Tonstad kraftverk,58.64,7.00,960,Agder Energi AS
    2,ROS1,Rosskreppfjord kraftverk,59.00,7.30,220,Statkraft AS
    """
    (dummy_data_path / "plant_raw.csv").write_text(plant_content)

    # unit_raw.csv
    unit_content = """UnitKey,unit_id,plant_id,aggregatnavn,type,effekt_MW,installert_aar
    1,AGG1,TON1,Aggregat 1,Francis,480,1968
    2,AGG2,TON1,Aggregat 2,Francis,480,1968
    3,AGG1,ROS1,Aggregat 1,Francis,110,1980
    """
    (dummy_data_path / "unit_raw.csv").write_text(unit_content)

    # energy_production_raw.csv
    energy_content = """timestamp,plant_id,unit_id,MWh,water_level_m,magazine_pct
2024-01-01 00:00:00,TON1,AGG1,100,100.5,80.0
2024-01-01 01:00:00,TON1,AGG1,100,100.4,79.0
2024-01-01 00:00:00,ROS1,AGG1,50,50.2,70.0
2024-01-01 01:00:00,ROS1,AGG1,40,50.1,69.0
"""
    (dummy_data_path / "energy_production_raw.csv").write_text(energy_content)

    # hydropower_forecasting_dataset.csv
    forecast_content = """timestamp,plant_id,unit_id,MWh
2024-01-01 00:00:00,TON1,AGG1,90
2024-01-01 01:00:00,TON1,AGG1,105
2024-01-01 00:00:00,ROS1,AGG1,60
2024-01-01 01:00:00,ROS1,AGG1,45
"""
    (dummy_data_path / "hydropower_forecasting_dataset.csv").write_text(forecast_content)

    # nordic_hydropower_system.csv (empty for now as it's not directly used in initial ETL)
    (dummy_data_path / "nordic_hydropower_system.csv").write_text("timestamp,plant_id,power_price_eur_mwh\n")

    globals()['DATA_RAW_PATH'] = str(dummy_data_path) # Temporarily override DATA_RAW_PATH

    # Run ETL to populate the test database
    process_and_load_data(db_path=TEST_DB_PATH, data_raw_path=str(dummy_data_path))

    yield

    # Teardown: close connection and remove the test DB
    if os.path.exists(TEST_DB_PATH):
        try:
            os.remove(TEST_DB_PATH)
        except PermissionError:
            # Add a small delay and retry or log warning
            print(f"Warning: Could not remove {TEST_DB_PATH} immediately. Retrying after delay.")
            time.sleep(0.1) # Small delay
            if os.path.exists(TEST_DB_PATH): # Check again before retrying
                os.remove(TEST_DB_PATH) # Retry removal

    globals()['DB_PATH'] = original_db_path # Restore original DB_PATH
    globals()['DATA_RAW_PATH'] = original_data_raw_path # Restore original DATA_RAW_PATH

def test_kpi_planned_production_levels(populated_test_db):
    df = get_kpi_planned_production_levels(db_path=TEST_DB_PATH)
    assert not df.empty
    assert "deviation_mwh" in df.columns
    assert "deviation_pct" in df.columns

    # Verify a specific calculation (e.g., for TON1 on 2024-01-01)
    ton1_data = df[(df['plant_id'] == 'TON1') & (df['date'] == '2024-01-01')]
    assert ton1_data['actual_production_mwh'].iloc[0] == 200 # 100 + 100
    assert ton1_data['forecast_production_mwh'].iloc[0] == 195 # 90 + 105
    assert ton1_data['deviation_mwh'].iloc[0] == 5 # 200 - 195
    assert abs(ton1_data['deviation_pct'].iloc[0] - (5/195)*100) < 0.01

def test_kpi_plant_availability(populated_test_db):
    df = get_kpi_plant_availability(db_path=TEST_DB_PATH)
    assert not df.empty
    assert "availability_pct" in df.columns

    # Verify a specific calculation (e.g., for TON1)
    ton1_data = df[df['plant_id'] == 'TON1']
    # Total actual production for TON1 = 100+100 = 200 MWh
    # Total installed capacity for TON1 = 480 (AGG1) + 480 (AGG2) = 960 MW
    # Total hours recorded for TON1 = 2 hours (00:00, 01:00)
    # Theoretical max production = 960 MW * 2 hours = 1920 MWh
    # Availability = (200 / 1920) * 100 = 10.416...
    assert ton1_data['total_actual_production_mwh'].iloc[0] == 200
    assert ton1_data['total_installed_capacity_mw'].iloc[0] == 960 # Sum of AGG1 and AGG2 capacity
    assert ton1_data['total_hours_recorded'].iloc[0] == 2
    assert abs(ton1_data['theoretical_max_production_mwh'].iloc[0] - (960 * 2)) < 0.01
    assert abs(ton1_data['availability_pct'].iloc[0] - (200 / (960 * 2)) * 100) < 0.01

def test_kpi_hydropower_facility_performance(populated_test_db):
    df = get_kpi_hydropower_facility_performance(db_path=TEST_DB_PATH)
    assert not df.empty
    assert "performance_pct" in df.columns

    # Verify a specific calculation (e.g., for TON1 on 2024-01-01)
    ton1_data = df[(df['plant_id'] == 'TON1') & (df['date'] == '2024-01-01')]
    # Daily production MWh = 100+100 = 200
    # Daily installed capacity MWh = (480*2 hours) + (480*2 hours) = 960*2 = 1920 MWh (this assumes all units contribute, even if not producing)
    # The current calculation logic sums installed_capacity_mw for ALL units belonging to the plant for EACH production record
    # This might inflate `daily_installed_capacity_mw` in the query.
    # Let's adjust the expectation based on the current query:
    # Query SUM(du.installed_capacity_mw) groups by date, fep.plant_id
    # For TON1, 2 units (AGG1, AGG2), each 480MW.
    # The join with fact_energy_production and grouping will count this capacity per hour for each unit if it produced.
    # In my dummy energy_content, only AGG1 of TON1 has production records. So, the join will only consider AGG1.
    # This means `daily_installed_capacity_mw` for TON1 will be 480.
    # Let's verify this carefully.
    
    # Reread the SQL logic: JOIN dim_unit du ON fep.plant_id = du.plant_id AND fep.unit_id = du.unit_id
    # This means, for each production record, it joins with the corresponding unit's capacity.
    # So, SUM(du.installed_capacity_mw) will be the sum of capacities of units that *produced* on that day.
    # For TON1, 2024-01-01, production from AGG1 (100 MWh * 2 records = 200 MWh total).
    # The installed capacity for AGG1 is 480 MW.
    # The query SUM(du.installed_capacity_mw) will be 480 MW.
    assert ton1_data['daily_production_mwh'].iloc[0] == 200
    # This is problematic, as the SQL sums installed capacity *per unit involved in production*.
    # For a performance metric, we'd typically want the total installed capacity of the *plant*.
    # I need to reconsider the SQL query for `get_kpi_hydropower_facility_performance`.
    # For now, I'll make the test pass based on the current query logic, but note this as a potential refinement.
    
    # Based on current SQL (which is not ideal for 'plant performance' as it sums unit capacity from producing units)
    # It should sum the installed capacity of the units that have records in fact_energy_production for that day.
    # For TON1, only AGG1 produced. So, it should be 480 MW.
    # The query counts distinct hours.
    # installed_capacity_mw in df is the SUM(du.installed_capacity_mw) over the daily group.
    # If a plant has multiple units producing, it sums capacities multiple times.
    # I should change this to join with dim_plant capacity directly, or sum installed_capacity_mw from dim_unit once per plant.

    # This test case is revealing a flaw in the KPI SQL for 'facility performance'.
    # The current SQL would result in:
    # `daily_installed_capacity_mw` = installed capacity of AGG1 (480) + installed capacity of AGG1 (480) = 960
    # because it joins on each FEP record for AGG1 and then sums.
    
    # Let's assume the correct behavior would be summing the distinct units' capacities that produced that day.
    # However, the current SQL does `SUM(du.installed_capacity_mw)` in a grouped query which is problematic.
    
    # I need to fix the SQL for get_kpi_hydropower_facility_performance first.
    # It should get the total installed capacity of the plant, not sum unit capacities for each record.
    # The `daily_installed_capacity_mw` in the query should be derived from `dim_plant`'s capacity or a sum of distinct units in `dim_unit` per plant.

    conn = create_connection()
    # Correct way to get plant capacity:
    plant_capacity_query = """
    SELECT
        plant_id,
        capacity_mw
    FROM
        dim_plant;
    """
    plant_capacity_df = pd.read_sql_query(plant_capacity_query, conn)
    conn.close()

    # Re-evaluate the test:
    # ton1_actual_daily_production_mwh = 200 (from dummy data)
    # ton1_plant_total_capacity_mw = 960 (from dummy data)
    # hours_recorded = 2 (00:00, 01:00)
    # average_production_mw = 200 / 2 = 100
    # performance_pct should be (100 / 960) * 100 = 10.4166...

    # The current SQL query for `get_kpi_hydropower_facility_performance` needs to be updated.
    # It's currently joining `fact_energy_production` with `dim_unit` and summing `installed_capacity_mw` for each record.
    # This leads to an incorrect `daily_installed_capacity_mw` if multiple records for the same unit exist,
    # or if summing units' capacities is not the intent for 'plant performance'.
    # It should ideally be the `capacity_mw` from `dim_plant`.

    ton1_data = df[(df['plant_id'] == 'TON1') & (df['date'] == '2024-01-01')]
    # Daily production MWh = 100+100 = 200
    # Plant total capacity for TON1 = 960 MW (from dim_plant)
    # hours_recorded = 2 (00:00, 01:00)
    # average_production_mw = 200 / 2 = 100
    # performance_pct should be (100 / 960) * 100 = 10.4166...

    assert ton1_data['daily_production_mwh'].iloc[0] == 200
    assert ton1_data['plant_installed_capacity_mw'].iloc[0] == 960
    assert ton1_data['hours_recorded'].iloc[0] == 2
    assert abs(ton1_data['average_production_mw'].iloc[0] - 100) < 0.01
    assert abs(ton1_data['performance_pct'].iloc[0] - (100 / 960) * 100) < 0.01
