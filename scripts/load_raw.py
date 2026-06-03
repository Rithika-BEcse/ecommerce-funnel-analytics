import os
import sys
import duckdb

def load_data_to_duckdb(csv_path="data/raw_events.csv", db_path="data/ecommerce.db"):
    if not os.path.exists(csv_path):
        print(f"Error: {csv_path} does not exist. Run generate_data.py first.")
        sys.exit(1)
        
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    print(f"Connecting to DuckDB database at: {db_path}")
    conn = duckdb.connect(db_path)
    
    # Load CSV using DuckDB's automatic CSV reader
    print(f"Loading raw data from {csv_path}...")
    
    try:
        # Create staging table from CSV with automatic schema detection
        conn.execute(f"""
            CREATE OR REPLACE TABLE raw_events AS 
            SELECT * FROM read_csv_auto('{csv_path}')
        """)
        
        # Verify loading and print schema
        row_count = conn.execute("SELECT COUNT(*) FROM raw_events").fetchone()[0]
        print(f"Successfully loaded {row_count} rows into table 'raw_events'.")
        
        print("\nTable Schema of 'raw_events':")
        schema_info = conn.execute("DESCRIBE raw_events").fetchall()
        for col in schema_info:
            print(f"  - {col[0]}: {col[1]}")
            
        print("\nSample Data (first 3 rows):")
        sample_rows = conn.execute("SELECT * FROM raw_events LIMIT 3").fetch_df()
        print(sample_rows.to_string())
        
    except Exception as e:
        print(f"An error occurred while loading data: {e}")
        conn.close()
        sys.exit(1)
        
    conn.close()
    print("Database connection closed.")

if __name__ == "__main__":
    load_data_to_duckdb()
