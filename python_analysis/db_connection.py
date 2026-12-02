from sqlalchemy import create_engine, text
from urllib.parse import quote_plus
import pandas as pd

# --- UPDATE YOUR MYSQL CREDENTIALS HERE ---
DB_HOST = "localhost"
DB_PORT = "3306"
DB_USER = "root"
DB_PASSWORD = "Aj@9993337594"  # <-- Replace with your MySQL password
DB_NAME = "sales_analysis_db"

def get_engine():
    """Creates and returns a SQLAlchemy engine for sales_analysis_db."""
    encoded_password = quote_plus(DB_PASSWORD)
    connection_url = f"mysql+pymysql://{DB_USER}:{encoded_password}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return create_engine(connection_url)

if __name__ == "__main__":
    try:
        engine = get_engine()
        with engine.connect() as conn:
            print("✅ Successfully connected to sales_analysis_db!\n")
            
            # Fetch all tables and their columns
            query = text("""
                SELECT TABLE_NAME, GROUP_CONCAT(COLUMN_NAME ORDER BY ORDINAL_POSITION SEPARATOR ', ') AS COLUMNS
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = :db_name
                GROUP BY TABLE_NAME
                ORDER BY TABLE_NAME;
            """)
            df_schema = pd.read_sql(query, conn, params={"db_name": DB_NAME})
            
            print("--- TABLES & COLUMNS ---")
            for _, row in df_schema.iterrows():
                print(f"{row['TABLE_NAME']}: {row['COLUMNS']}")
                
    except Exception as e:
        print("❌ Connection failed:", e)