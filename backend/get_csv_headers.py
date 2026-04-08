import os
import pandas as pd

data_dir = r"c:\Users\athar\Desktop\PILOT_ALLOCATION_SYSTEM\data"
tables = []
for f in os.listdir(data_dir):
    if f.endswith('.csv'):
        table_name = f.replace('_rows.csv', '')
        df = pd.read_csv(os.path.join(data_dir, f), nrows=1)
        headers = df.columns.tolist()
        tables.append(f"Table: {table_name} ({', '.join(headers)})")

with open(r"c:\Users\athar\Desktop\PILOT_ALLOCATION_SYSTEM\backend\headers.txt", "w") as f:
    f.write('\n'.join(tables))
