import pandas as pd
import sqlite3
import pytest
import os
import time
from src.etl_pipeline import (
    create_connection, create_tables, load_raw_csv, process_and_load_data,
    DATA_RAW_PATH, DB_PATH
)

# Define a temporary database path for testing
TEST_DB_PATH = "data/test_energicontroller.db"

# Fixture to set up a clean database for each test
@pytest.fixture
def clean_test_db():
    # Ensure the test data directory exists
    os.makedirs(os.path.dirname(TEST_DB_PATH), exist_ok=True)
    # Remove existing test DB if it exists
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)
    
    # Temporarily override DB_PATH for testing
    original_db_path = DB_PATH
    globals()['DB_PATH'] = TEST_DB_PATH

    conn = create_connection(db_path=TEST_DB_PATH)
    create_tables(conn)
    conn.close() # Close the connection used for setup

    yield TEST_DB_PATH # Yield the path to the database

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

# Fixture to create dummy CSV files for testing
@pytest.fixture
def dummy_csv_files(tmp_path):
    # Create dummy data within a temporary directory
    dummy_data_path = tmp_path / DATA_RAW_PATH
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
2024-01-01 00:00:00,ROS1,AGG1,50,50.2,70.0
"""
    (dummy_data_path / "energy_production_raw.csv").write_text(energy_content)

    # hydropower_forecasting_dataset.csv
    forecast_content = """timestamp,plant_id,unit_id,MWh
2024-01-01 00:00:00,TON1,AGG1,90
2024-01-01 00:00:00,ROS1,AGG1,60
"""
    (dummy_data_path / "hydropower_forecasting_dataset.csv").write_text(forecast_content)

    # nordic_hydropower_system.csv (empty for now as it's not directly used in initial ETL)
    (dummy_data_path / "nordic_hydropower_system.csv").write_text("timestamp,plant_id,power_price_eur_mwh\n")

    original_data_raw_path = DATA_RAW_PATH
    globals()['DATA_RAW_PATH'] = str(dummy_data_path) # Temporarily override DATA_RAW_PATH

    yield

    globals()['DATA_RAW_PATH'] = original_data_raw_path # Restore original DATA_RAW_PATH

def test_create_connection():
    conn = create_connection(db_path=TEST_DB_PATH)
    assert conn is not None
    conn.close()
    # Check if the database file was created
    assert os.path.exists(TEST_DB_PATH)

def test_create_tables(clean_test_db):
    conn = create_connection(db_path=TEST_DB_PATH)
    cursor = conn.cursor()

    # Check if tables exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='dim_owner';")
    assert cursor.fetchone() is not None
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='dim_plant';")
    assert cursor.fetchone() is not None
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='dim_unit';")
    assert cursor.fetchone() is not None
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='fact_energy_production';")
    assert cursor.fetchone() is not None
    conn.close()

def test_load_raw_csv_success(dummy_csv_files):
    # dummy_csv_files fixture sets globals()['DATA_RAW_PATH']
    df = load_raw_csv("owner_raw.csv", data_raw_path=globals()['DATA_RAW_PATH'])
    assert not df.empty
    assert "owner_name" in df.columns

def test_load_raw_csv_not_found(dummy_csv_files):
    # dummy_csv_files fixture sets globals()['DATA_RAW_PATH']
    df = load_raw_csv("non_existent.csv", data_raw_path=globals()['DATA_RAW_PATH'])
    assert df.empty

def test_process_and_load_data(clean_test_db, dummy_csv_files):
    # dummy_csv_files fixture sets globals()['DATA_RAW_PATH']
    process_and_load_data(db_path=TEST_DB_PATH, data_raw_path=globals()['DATA_RAW_PATH'])
    
    with create_connection(db_path=TEST_DB_PATH) as conn:
        # Verify dim_owner
        owner_df = pd.read_sql("SELECT * FROM dim_owner", conn)
        assert not owner_df.empty
        assert len(owner_df) == 2
        assert "Agder Energi AS" in owner_df['owner_name'].tolist()

        # Verify dim_plant
        plant_df = pd.read_sql("SELECT * FROM dim_plant", conn)
        assert not plant_df.empty
        assert len(plant_df) == 2
        assert "TON1" in plant_df['plant_id'].tolist()
        assert "Kristiansand,Oslo" in plant_df['location'].tolist() # This might be an issue if lat/lon are not unique

        # Verify dim_unit
        unit_df = pd.read_sql("SELECT * FROM dim_unit", conn)
        assert not unit_df.empty
        assert len(unit_df) == 3
        assert ("TON1", "AGG1") in list(zip(unit_df['plant_id'], unit_df['unit_id']))

        # Verify fact_energy_production
        fact_df = pd.read_sql("SELECT * FROM fact_energy_production", conn)
        assert not fact_df.empty
        assert len(fact_df) == 2
        assert fact_df['production_mwh'].sum() == 150 # 100 + 50
        assert fact_df['forecast_production_mwh'].sum() == 150 # 90 + 60
