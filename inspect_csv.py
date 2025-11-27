import sys
import gzip
import csv
import argparse

parser = argparse.ArgumentParser(description='Inspect a (possibly gzipped) CSV file and print a concise summary.')
parser.add_argument('path', help='Path to CSV file (can be .gz)')
parser.add_argument('--sample', type=int, default=200, help='Number of sample rows to read')
args = parser.parse_args()

path = args.path
sample_n = args.sample

def open_text(path):
    if path.endswith('.gz'):
        return gzip.open(path, mode='rt', encoding='utf-8', errors='replace')
    return open(path, mode='r', encoding='utf-8', errors='replace')

# Read a sample chunk for sniffing
with open_text(path) as f:
    sample_text = f.read(65536)

sniffer = csv.Sniffer()
try:
    dialect = sniffer.sniff(sample_text)
    delim = dialect.delimiter
except Exception:
    delim = ','

has_header = False
try:
    has_header = sniffer.has_header(sample_text)
except Exception:
    has_header = False

rows = []
max_cols = 0
with open_text(path) as f:
    reader = csv.reader(f, delimiter=delim)
    for i, row in enumerate(reader):
        if i >= sample_n:
            break
        rows.append(row)
        if len(row) > max_cols:
            max_cols = len(row)

if not rows:
    print('File appears empty or could not be read.')
    sys.exit(0)

if has_header and len(rows) > 0:
    header = rows[0]
    data_rows = rows[1:]
else:
    header = [f'col{i+1}' for i in range(max_cols)]
    data_rows = rows

# Normalize rows to max_cols
for r in data_rows:
    if len(r) < max_cols:
        r.extend([''] * (max_cols - len(r)))

# Compute missing values in sample
missing = [0] * max_cols
for r in data_rows:
    for i, v in enumerate(r):
        if v is None or v == '' or v.strip().lower() in ('nan', 'na', 'null'):
            missing[i] += 1

print('Path:', path)
print('Detected delimiter:', repr(delim))
print('Header detected by sniff:', has_header)
print('Sample rows read (including header if present):', len(rows))
print('Columns (in sample):', max_cols)
print('Column names (first 20):')
for i, name in enumerate(header[:20]):
    print(f'  {i+1}. {name}')

print('\nMissing counts in sample data rows (not counting header):')
for i, name in enumerate(header[:max_cols]):
    print(f'  {i+1}. {name}: {missing[i]}')

print('\nSample data rows (up to 20):')
for r in data_rows[:20]:
    print('|'.join(r))

# Offer a quick full-row count suggestion (plain, no complex escaping)
print('\nNote: This tool sampled only up to {} rows.'.format(sample_n))
print('To count all rows in the gzipped file, you can run these commands in PowerShell:')
print('  python - <<PY')
print('  import gzip')
print('  path = r"{}"'.format(path) + '  ')
print('  print(sum(1 for _ in gzip.open(path, "rt", encoding="utf-8")))')
print('  PY')
