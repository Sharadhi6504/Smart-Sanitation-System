import sys
import argparse
import pandas as pd
import numpy as np
from pathlib import Path

parser = argparse.ArgumentParser(description='Clean and feature-engineer a gzipped CSV for ML.')
parser.add_argument('path', help='Path to gzipped CSV')
parser.add_argument('--out', help='Output path (Parquet). Default: workspace/sensor_training_data_clean.parquet', default=r'C:\Users\Shrads\mini\sensor_training_data_clean.parquet')
args = parser.parse_args()

p = Path(args.path)
out_path = Path(args.out)

print('Reading:', p)
try:
    df = pd.read_csv(p, compression='gzip', low_memory=False)
except Exception as e:
    print('Error reading CSV:', e)
    sys.exit(1)

print('Initial shape:', df.shape)

# Ensure timestamp parsed
if 'timestamp' in df.columns:
    try:
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    except Exception:
        df['timestamp'] = pd.to_datetime(df['timestamp'].astype(str), errors='coerce')
else:
    print("Warning: 'timestamp' column not found.")

# Create time-based features from parsed timestamp
if 'timestamp' in df.columns:
    ts = df['timestamp']
    df['ts_hour'] = ts.dt.hour
    df['ts_dow'] = ts.dt.dayofweek
    df['ts_minute_of_day'] = ts.dt.hour * 60 + ts.dt.minute
    df['ts_is_weekend'] = ts.dt.dayofweek.isin([5, 6]).astype(int)

# If hour/day_of_week already exist, leave them but keep engineered ones too

# Normalize boolean-like columns
bool_candidates = ['ventilation_on', 'early_odor_buildup']
for c in bool_candidates:
    if c in df.columns:
        # Convert reliably to 0/1 ints
        df[c] = pd.to_numeric(df[c], errors='coerce').fillna(0).astype(int)

# Convert numeric-like columns to numeric dtypes
numeric_candidates = ['air_ppm','temperature','humidity','time_since_flush','uses_since_flush','usage_intensity','status_code','hour','day_of_week']
for c in numeric_candidates:
    if c in df.columns:
        df[c] = pd.to_numeric(df[c], errors='coerce')

# Categorical handling for 'status'
if 'status' in df.columns:
    df['status'] = df['status'].astype('category')

# Missing value handling: simple strategy (median for numeric, mode or 'UNKNOWN' for categorical)
nums = df.select_dtypes(include=[np.number]).columns.tolist()
cats = df.select_dtypes(include=['category','object']).columns.tolist()

print('\nMissing values before imputation:')
print(df.isna().sum())

for c in nums:
    med = df[c].median()
    if np.isnan(med):
        # if column all NaN, fill with 0
        df[c] = df[c].fillna(0)
    else:
        df[c] = df[c].fillna(med)

for c in cats:
    try:
        mode = df[c].mode(dropna=True)
        if len(mode) > 0 and pd.notna(mode.iloc[0]):
            df[c] = df[c].fillna(mode.iloc[0])
        else:
            df[c] = df[c].fillna('UNKNOWN')
    except Exception:
        df[c] = df[c].fillna('UNKNOWN')

print('\nMissing values after imputation:')
print(df.isna().sum())

# Basic stats for numeric columns
print('\nNumeric summary (first 20 columns):')
print(df[nums[:20]].describe().transpose())

# Save to parquet with fallback to gz CSV if pyarrow/fastparquet missing
try:
    df.to_parquet(out_path, index=False)
    print('\nWrote cleaned Parquet to:', out_path)
except Exception as e:
    fallback = out_path.with_suffix('.clean.csv.gz')
    print('Parquet write failed (missing engine?). Falling back to gzipped CSV. Error:', e)
    df.to_csv(fallback, index=False, compression='gzip')
    print('Wrote cleaned gz CSV to:', fallback)

# Print sample rows
print('\nSample rows:')
print(df.head(10).to_string(index=False))

print('\nDone.')
