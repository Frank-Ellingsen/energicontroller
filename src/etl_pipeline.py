import pandas as pd
import os
import sqlite3

# Define paths
DATA_RAW_PATH = "Data" # Assuming Data folder is at the root of the project
DB_PATH = "data/energicontroller.db" # SQLite database file

# Ensure data directory for DB exists
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

def create_connection(db_path=DB_PATH):
    """Create a database connection to the SQLite database."""
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        return conn
    except sqlite3.Error as e:
        print(f"Error connecting to database: {e}")
    return conn

def create_tables(conn):
    """Create tables in the SQLite database."""
    cursor = conn.cursor()

    # Drop tables if they exist (for development/testing)
    cursor.execute("DROP TABLE IF EXISTS fact_energy_production;")
    cursor.execute("DROP TABLE IF EXISTS dim_unit;")
    cursor.execute("DROP TABLE IF EXISTS dim_plant;")
    cursor.execute("DROP TABLE IF EXISTS dim_owner;")

    # Dimension table for Owners
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS dim_owner (
        owner_id INTEGER PRIMARY KEY AUTOINCREMENT,
        owner_name TEXT NOT NULL UNIQUE,
        corporate_id TEXT,
        address TEXT
    );
    """)

    # Dimension table for Plants
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS dim_plant (
        plant_id TEXT PRIMARY KEY, -- Assuming plant_id from raw data is unique and suitable as PK
        plant_name TEXT NOT NULL,
        location TEXT,
        capacity_mw REAL,
        eier_hovedaksjonær_raw TEXT, -- Store raw owner name for reference/joining
        owner_id INTEGER, -- Foreign key to dim_owner
        FOREIGN KEY (owner_id) REFERENCES dim_owner (owner_id)
    );
    """)

    # Dimension table for Units
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS dim_unit (
        unit_id TEXT NOT NULL,
        plant_id TEXT NOT NULL, -- Foreign key to dim_plant
        unit_name TEXT,
        unit_type TEXT,
        installed_capacity_mw REAL,
        start_year INTEGER,
        PRIMARY KEY (plant_id, unit_id), -- Composite Primary Key
        FOREIGN KEY (plant_id) REFERENCES dim_plant (plant_id)
    );
    """)

    # Fact table for Energy Production
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fact_energy_production (
        production_sk INTEGER PRIMARY KEY AUTOINCREMENT, -- Surrogate key
        timestamp DATETIME NOT NULL,
        plant_id TEXT NOT NULL,
        unit_id TEXT,
        production_mwh REAL,
        forecast_production_mwh REAL, -- From hydropower_forecasting_dataset.csv
        price_eur_mwh REAL, -- From nordic_hydropower_system.csv
        water_level_m REAL,
        magazine_pct REAL,
        FOREIGN KEY (plant_id) REFERENCES dim_plant (plant_id),
        FOREIGN KEY (unit_id) REFERENCES dim_unit (unit_id)
    );
    """)
    conn.commit()

def load_raw_csv(file_name, data_raw_path=DATA_RAW_PATH):
    """Loads a raw CSV file into a pandas DataFrame."""
    file_path = os.path.join(data_raw_path, file_name)
    try:
        df = pd.read_csv(file_path)
        print(f"Successfully loaded {file_name}")
        return df
    except FileNotFoundError:
        print(f"Error: {file_name} not found at {file_path}")
        return pd.DataFrame()
    except Exception as e:
        print(f"Error loading {file_name}: {e}")
        return pd.DataFrame()

def process_and_load_data(db_path=DB_PATH, data_raw_path=DATA_RAW_PATH):
    """Orchestrates loading, processing, and loading data into the SQLite DB."""
    conn = create_connection(db_path)
    if conn is None:
        return

    create_tables(conn)

    # Load raw data
    owner_raw_df = load_raw_csv("owner_raw.csv", data_raw_path)
    plant_raw_df = load_raw_csv("plant_raw.csv", data_raw_path)
    unit_raw_df = load_raw_csv("unit_raw.csv", data_raw_path)
    energy_production_raw_df = load_raw_csv("energy_production_raw.csv", data_raw_path)
    hydropower_forecasting_df = load_raw_csv("hydropower_forecasting_dataset.csv", data_raw_path)
    nordic_hydropower_system_df = load_raw_csv("nordic_hydropower_system.csv", data_raw_path)


    # Process dim_owner
    if not owner_raw_df.empty:
        owner_df_to_load = owner_raw_df[['owner_name', 'org_nummer', 'hovedkontor']].copy()
        owner_df_to_load.rename(columns={
            'org_nummer': 'corporate_id',
            'hovedkontor': 'address'
        }, inplace=True)
        # Handle potential duplicates in owner_name if necessary, before inserting
        owner_df_to_load.drop_duplicates(subset=['owner_name'], inplace=True)
        owner_df_to_load.to_sql('dim_owner', conn, if_exists='append', index=False)
        print("Loaded dim_owner.")

    # Process dim_plant
    if not plant_raw_df.empty:
        owners_in_db = pd.read_sql("SELECT owner_id, owner_name FROM dim_owner", conn)

        plant_df_to_load = plant_raw_df[[
            'plant_id', 'plant_name', 'koordinat_lat', 'koordinat_lon',
            'total_effekt_MW', 'eier_hovedaksjonær'
        ]].copy()
        plant_df_to_load.loc[:, 'location'] = plant_df_to_load['koordinat_lat'].astype(str) + ',' + plant_df_to_load['koordinat_lon'].astype(str)
        plant_df_to_load.rename(columns={
            'total_effekt_MW': 'capacity_mw',
            'eier_hovedaksjonær': 'eier_hovedaksjonær_raw'
        }, inplace=True)

        plant_df_to_load = pd.merge(
            plant_df_to_load,
            owners_in_db,
            left_on='eier_hovedaksjonær_raw',
            right_on='owner_name',
            how='left'
        )
        plant_df_to_load.loc[:, 'owner_id'] = plant_df_to_load['owner_id'].fillna(-1).astype(int) # Handle owners not found

        plant_df_to_load = plant_df_to_load[[
            'plant_id', 'plant_name', 'location', 'capacity_mw',
            'eier_hovedaksjonær_raw', 'owner_id'
        ]]
        plant_df_to_load.to_sql('dim_plant', conn, if_exists='append', index=False)
        print("Loaded dim_plant.")

    # Process dim_unit
    if not unit_raw_df.empty:
        unit_df_to_load = unit_raw_df[[
            'unit_id', 'plant_id', 'aggregatnavn', 'type',
            'effekt_MW', 'installert_år'
        ]].copy()
        unit_df_to_load.rename(columns={
            'aggregatnavn': 'unit_name',
            'type': 'unit_type',
            'effekt_MW': 'installed_capacity_mw',
            'installert_år': 'start_year'
        }, inplace=True)
        unit_df_to_load.to_sql('dim_unit', conn, if_exists='append', index=False)
        print("Loaded dim_unit.")

    # Process fact_energy_production
    if not energy_production_raw_df.empty:
        fact_df_to_load = energy_production_raw_df[[
            'timestamp', 'plant_id', 'unit_id', 'MWh', 'water_level_m', 'magazine_pct'
        ]].copy()
        fact_df_to_load.rename(columns={
            'MWh': 'production_mwh'
        }, inplace=True)
        fact_df_to_load.loc[:, 'timestamp'] = pd.to_datetime(fact_df_to_load['timestamp'])

        # Merge with forecast data
        if not hydropower_forecasting_df.empty:
            forecast_data = hydropower_forecasting_df[['timestamp', 'plant_id', 'unit_id', 'MWh']].copy()
            forecast_data.loc[:, 'timestamp'] = pd.to_datetime(forecast_data['timestamp'])
            # Assuming 'MWh' in forecasting dataset is the forecast for production
            forecast_data.rename(columns={'MWh': 'forecast_production_mwh'}, inplace=True)

            fact_df_to_load = pd.merge(
                fact_df_to_load,
                forecast_data,
                on=['timestamp', 'plant_id', 'unit_id'],
                how='left'
            )

        # Merge with price data from nordic_hydropower_system_df
        if not nordic_hydropower_system_df.empty:
            price_data = nordic_hydropower_system_df[['timestamp', 'plant_id', 'unit_id', 'power_price_eur_mwh']].copy()
            price_data.loc[:, 'timestamp'] = pd.to_datetime(price_data['timestamp'])
            price_data.rename(columns={'power_price_eur_mwh': 'price_eur_mwh'}, inplace=True)
            
            # Map production plant_id to price plant_id (e.g., TON1 -> TON)
            # We create a temporary column in fact_df_to_load for the merge
            fact_df_to_load['plant_id_for_price'] = fact_df_to_load['plant_id'].str.replace('\d+', '', regex=True)

            fact_df_to_load = pd.merge(
                fact_df_to_load,
                price_data,
                left_on=['timestamp', 'plant_id_for_price', 'unit_id'],
                right_on=['timestamp', 'plant_id', 'unit_id'],
                how='left',
                suffixes=('', '_price_source')
            )
            # Cleanup
            fact_df_to_load.drop(columns=['plant_id_for_price', 'plant_id_price_source'], inplace=True)

        # Convert timestamp to string for SQLite compatibility
        fact_df_to_load.loc[:, 'timestamp'] = pd.to_datetime(fact_df_to_load['timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')

        fact_df_to_load.to_sql('fact_energy_production', conn, if_exists='append', index=False)
        print("Loaded fact_energy_production.")

    conn.close()
    print("ETL process completed and database connection closed.")

if __name__ == '__main__':
    process_and_load_data()
