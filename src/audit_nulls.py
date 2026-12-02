
import pandas as pd
from pathlib import Path

# Project directory
PROJECT_DIR = Path(__file__).resolve().parents[1]

# Processed data folder
DATA_DIR = PROJECT_DIR / "data" / "processed"

print("=" * 70)
print("       SALES ANALYSIS - NULL VALUES AUDIT")
print("=" * 70)

# Find all processed CSV files
csv_files = sorted(DATA_DIR.glob("*.csv"))

if not csv_files:
    print("No CSV files found!")
else:
    for file in csv_files:
        df = pd.read_csv(file)

        null_counts = df.isnull().sum()
        total_nulls = null_counts.sum()

        print("\n" + "-" * 70)
        print(f"FILE: {file.name}")
        print("-" * 70)

        print(f"Total Rows: {len(df)}")
        print(f"Total Columns: {len(df.columns)}")
        print(f"Total NULL Values: {total_nulls}")

        if total_nulls == 0:
            print("STATUS: No missing values found!")
        else:
            print("STATUS: Missing values detected")
            print("\nMissing Values by Column:")

            missing = null_counts[null_counts > 0]

            for column, count in missing.items():
                percentage = (count / len(df)) * 100
                print(
                    f"{column}: {count} "
                    f"({percentage:.2f}%)"
                )

print("\n" + "=" * 70)
print("              AUDIT COMPLETED")
print("=" * 70)
