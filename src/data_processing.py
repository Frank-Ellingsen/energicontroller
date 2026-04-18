import pandas as pd
import os

DATA_PATH = "Data" # Assuming Data folder is at the root of the project

def load_owner_data():
    """Loads owner data from owner_raw.csv."""
    file_path = os.path.join(DATA_PATH, "owner_raw.csv")
    return pd.read_csv(file_path)

def load_plant_data():
    """Loads plant data from plant_raw.csv."""
    file_path = os.path.join(DATA_PATH, "plant_raw.csv")
    return pd.read_csv(file_path)

def load_unit_data():
    """Loads unit data from unit_raw.csv."""
    file_path = os.path.join(DATA_PATH, "unit_raw.csv")
    return pd.read_csv(file_path)

def load_energy_production_data():
    """Loads energy production data from energy_production_raw.csv and parses timestamp."""
    file_path = os.path.join(DATA_PATH, "energy_production_raw.csv")
    df = pd.read_csv(file_path)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    return df

def get_merged_data():
    """
    Loads and merges owner, plant, unit, and energy production data.
    """
    owner_df = load_owner_data()
    plant_df = load_plant_data()
    unit_df = load_unit_data()
    energy_df = load_energy_production_data()

    # Merge energy data with plant and unit data
    # Assuming 'plant_id' and 'unit_id' are common keys
    # Merge energy_df with plant_df on plant_id
    merged_df = pd.merge(energy_df, plant_df, on='plant_id', how='left', suffixes=('_energy', '_plant'))

    # Merge the result with unit_df on unit_id and plant_id
    # We need to be careful with 'plant_id' as it exists in both, so let's use the one from energy_df
    # Assuming unit_id is unique within a plant_id
    merged_df = pd.merge(merged_df, unit_df, on=['unit_id', 'plant_id'], how='left', suffixes=('_merged', '_unit'))

    # Merge with owner_df using 'eier_hovedaksjonær' from plant_df and 'owner_name' from owner_df
    # Need to handle potential mismatches in naming conventions if any
    merged_df = pd.merge(merged_df, owner_df, left_on='eier_hovedaksjonær', right_on='owner_name', how='left', suffixes=('_plant_owner', '_owner'))

    return merged_df

if __name__ == '__main__':
    # Example usage:
    df = get_merged_data()
    print(df.head())
    print(df.info())
