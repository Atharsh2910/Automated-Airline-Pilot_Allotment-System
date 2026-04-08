import os
import pandas as pd

DATA_DIR = r"c:\Users\athar\Desktop\PILOT_ALLOCATION_SYSTEM\data"

for file in sorted(os.listdir(DATA_DIR)):
    if file.endswith('.csv'):
        print(f"--- {file} ---")
        try:
            df = pd.read_csv(os.path.join(DATA_DIR, file), nrows=1)
            print(df.head(1).to_string())
            print("\n")
        except Exception as e:
            print(f"Error reading {file}: {e}\n")
