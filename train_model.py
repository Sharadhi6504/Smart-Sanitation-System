#!/usr/bin/env python3
"""
Train a binary classifier to predict `early_odor_buildup` from sensor data.

Usage example (use forward slashes or raw strings on Windows):
    python train_model.py \
        --input "C:/Users/Shrads/Downloads/ML/sensor_training_data.csv.gz" \
        --out-model "C:/Users/Shrads/mini/early_odor_model.joblib" \
        --out-report "C:/Users/Shrads/mini/training_report.txt"

This script creates a simple preprocessing pipeline, fits a LogisticRegression
and RandomForest, compares them on the test set, and writes the best model
to disk (joblib). It prints metrics to stdout and writes a small report.
"""
import argparse
from pathlib import Path
import gzip
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
import joblib


def load_and_engineer(path: Path):
    # Read gzipped CSV
    df = pd.read_csv(path, compression='gzip', low_memory=False)

    # Parse timestamp if present
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df['ts_hour'] = df['timestamp'].dt.hour
        df['ts_dow'] = df['timestamp'].dt.dayofweek
        df['ts_minute_of_day'] = df['timestamp'].dt.hour * 60 + df['timestamp'].dt.minute
        df['ts_is_weekend'] = df['timestamp'].dt.dayofweek.isin([5, 6]).astype(int)

    # Normalize boolean-like columns
    for c in ['ventilation_on', 'early_odor_buildup']:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors='coerce')

    # Numeric conversions
    numeric_cols = ['air_ppm', 'temperature', 'humidity', 'time_since_flush',
                    'uses_since_flush', 'usage_intensity', 'status_code',
                    'hour', 'day_of_week', 'ts_hour', 'ts_dow', 'ts_minute_of_day', 'ts_is_weekend']
    numeric_cols = [c for c in numeric_cols if c in df.columns]
    for c in numeric_cols:
        df[c] = pd.to_numeric(df[c], errors='coerce')

    # Categorical handling
    cat_cols = []
    if 'status' in df.columns:
        cat_cols.append('status')

    # Target
    if 'early_odor_buildup' not in df.columns:
        raise RuntimeError("Target column 'early_odor_buildup' not found in data")

    # Simple imputation for missing values will be handled inside pipeline
    X = df.drop(columns=['early_odor_buildup'])
    y = pd.to_numeric(df['early_odor_buildup'], errors='coerce')

    # Drop rows where target is NaN
    mask = y.notna()
    X = X.loc[mask].reset_index(drop=True)
    y = y.loc[mask].astype(int).reset_index(drop=True)

    return X, y, numeric_cols, cat_cols


def build_pipeline(numeric_features, categorical_features):
    numeric_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler())
    ])

    categorical_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='most_frequent')),
        ('onehot', OneHotEncoder(handle_unknown='ignore', sparse=False))
    ])

    preprocessor = ColumnTransformer(transformers=[
        ('num', numeric_transformer, numeric_features),
        ('cat', categorical_transformer, categorical_features)
    ], remainder='drop')

    return preprocessor


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True)
    parser.add_argument('--out-model', required=True)
    parser.add_argument('--out-report', required=False)
    parser.add_argument('--test-size', type=float, default=0.2)
    parser.add_argument('--random-state', type=int, default=42)
    parser.add_argument('--time-based', action='store_true', help='Use a time-based train/test split (no stratification).')
    parser.add_argument('--time-cutoff', type=str, default=None, help='If set, use this ISO timestamp as cutoff: rows >= cutoff -> test set. Example: 2025-11-01T00:00:00')
    args = parser.parse_args()

    input_path = Path(args.input)
    out_model = Path(args.out_model)
    out_report = Path(args.out_report) if args.out_report else None

    print('Loading and preprocessing data...')
    X, y, numeric_cols, cat_cols = load_and_engineer(input_path)
    print('Features:', len(X.columns), 'Numeric:', len(numeric_cols), 'Categorical:', len(cat_cols))

    # Use only columns we converted + any remaining numeric ones
    # For simplicity use the numeric_cols plus the engineered time features and provided categorical
    features = numeric_cols + [c for c in cat_cols]
    features = [f for f in features if f in X.columns]
    if not features:
        raise RuntimeError('No features available after preprocessing')

    Xf = X[features]

    # train-test split
    if args.time_based:
        # time-based split (no stratify). Requires `timestamp` column present in original X.
        if 'timestamp' not in X.columns:
            raise RuntimeError("Time-based split requested but 'timestamp' column not found in data")
        # ensure timestamps are datetimes
        X['timestamp'] = pd.to_datetime(X['timestamp'], errors='coerce')
        if args.time_cutoff:
            cutoff = pd.to_datetime(args.time_cutoff)
            mask_test = X['timestamp'] >= cutoff
            if mask_test.sum() == 0:
                raise RuntimeError('time-cutoff results in empty test set; choose an earlier cutoff or use --test-size')
            if (~mask_test).sum() == 0:
                raise RuntimeError('time-cutoff results in empty train set; choose a later cutoff or use --test-size')
            X_train = X.loc[~mask_test].reset_index(drop=True)
            X_test = X.loc[mask_test].reset_index(drop=True)
            y_train = y.loc[X_train.index].reset_index(drop=True)
            y_test = y.loc[X_test.index].reset_index(drop=True)
        else:
            # sort by timestamp and take the last fraction as test
            ordered = X.sort_values('timestamp').reset_index()
            n = len(ordered)
            n_test = max(1, int(n * args.test_size))
            test_idx = ordered.index[-n_test:]
            train_idx = ordered.index[:-n_test]
            X_train = X.loc[train_idx].reset_index(drop=True)
            X_test = X.loc[test_idx].reset_index(drop=True)
            # y uses the same original index positions
            y_train = y.loc[train_idx].reset_index(drop=True)
            y_test = y.loc[test_idx].reset_index(drop=True)
    else:
        # random (stratified) split
        X_train, X_test, y_train, y_test = train_test_split(
            Xf, y, test_size=args.test_size, random_state=args.random_state, stratify=y)

    preprocessor = build_pipeline(numeric_features=[c for c in features if c in numeric_cols],
                                  categorical_features=[c for c in features if c in cat_cols])

    # Candidate estimators
    models = {
        'logreg': Pipeline(steps=[('pre', preprocessor), ('clf', LogisticRegression(max_iter=1000))]),
        'rf': Pipeline(steps=[('pre', preprocessor), ('clf', RandomForestClassifier(n_estimators=200, random_state=args.random_state))])
    }

    results = {}
    for name, pipe in models.items():
        print(f'Fitting {name}...')
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        proba = pipe.predict_proba(X_test)[:, 1] if hasattr(pipe, 'predict_proba') else None
        report = classification_report(y_test, preds, digits=4)
        cm = confusion_matrix(y_test, preds)
        auc = roc_auc_score(y_test, proba) if proba is not None else None
        print('Model:', name)
        print(report)
        print('Confusion matrix:\n', cm)
        print('ROC-AUC:', auc)
        results[name] = {'pipeline': pipe, 'report': report, 'cm': cm, 'auc': auc}

    # Select best model by AUC if available, else by F1 score
    best_name = None
    best_score = -1
    for name, r in results.items():
        score = r['auc'] if r['auc'] is not None else 0
        if score > best_score:
            best_score = score
            best_name = name

    print('\nBest model:', best_name, 'score:', best_score)
    best_model = results[best_name]['pipeline']

    # Save model
    joblib.dump(best_model, out_model)
    print('Saved model to', out_model)

    # Write a concise report
    if out_report:
        with open(out_report, 'w', encoding='utf-8') as f:
            f.write('Best model: ' + str(best_name) + '\n')
            f.write('AUC: ' + str(results[best_name]['auc']) + '\n')
            f.write('\nClassification report:\n')
            f.write(results[best_name]['report'])
            f.write('\nConfusion matrix:\n')
            f.write(str(results[best_name]['cm']))
        print('Wrote training report to', out_report)


if __name__ == '__main__':
    main()
