import pandas as pd
import sqlite3
import os
from src.etl_pipeline import DB_PATH

def export_for_pbi(db_path=DB_PATH, export_dir='Data/pbi_export'):
    """
    Exports the SQLite Star Schema to CSV files for Power BI ingestion.
    """
    if not os.path.exists(export_dir):
        os.makedirs(export_dir)
    
    conn = sqlite3.connect(db_path)
    
    tables = ['dim_owner', 'dim_plant', 'dim_unit', 'fact_energy_production']
    
    for table in tables:
        df = pd.read_sql_query(f"SELECT * FROM {table}", conn)
        # Ensure timestamp is in a format PBI loves
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
        file_path = os.path.join(export_dir, f"{table}.csv")
        df.to_csv(file_path, index=False)
        print(f"Exported {table} to {file_path}")
        
    conn.close()

if __name__ == '__main__':
    export_for_pbi()
