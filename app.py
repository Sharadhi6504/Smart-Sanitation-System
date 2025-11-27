import os
from typing import Dict, Any
from fastapi import FastAPI, HTTPException, Request
import os
import numpy as np
from pydantic import BaseModel
import joblib
import pandas as pd

MODEL_PATH = os.environ.get('MODEL_PATH', r'C:\Users\Shrads\mini\early_odor_model_time_split.joblib')
API_KEY = os.environ.get('API_KEY')

app = FastAPI(title='Early Odor Prediction')


class PredictRequest(BaseModel):
    data: Dict[str, Any]


@app.on_event('startup')
def load_model():
    global pipeline, required_columns
    try:
        pipeline = joblib.load(MODEL_PATH)
    except Exception as e:
        raise RuntimeError(f'Failed to load model at {MODEL_PATH}: {e}')

    # attempt to infer required input columns from the fitted preprocessor
    required_columns = []
    pre = None
    if hasattr(pipeline, 'named_steps'):
        pre = pipeline.named_steps.get('pre')

    if pre is not None and hasattr(pre, 'transformers_'):
        for name, trans, cols in pre.transformers_:
            if cols == 'remainder':
                continue
            # cols might be list-like or a single column name
            try:
                # only keep string column names; skip numeric indices or other objects
                if isinstance(cols, (list, tuple, pd.Index)):
                    for c in cols:
                        if isinstance(c, str):
                            required_columns.append(c)
                else:
                    if isinstance(cols, str):
                        required_columns.append(cols)
            except Exception:
                # fallback: ignore
                pass


def ensure_required_columns(df: pd.DataFrame):
    """Ensure dataframe contains all required columns. Missing columns are added with NaN."""
    if 'required_columns' in globals() and required_columns:
        for c in required_columns:
            if c not in df.columns:
                df[c] = np.nan
    return df


@app.post('/predict')
def predict(req: PredictRequest, request: Request):
    # API key enforcement
    if API_KEY:
        key = request.headers.get('x-api-key')
        if not key or key != API_KEY:
            raise HTTPException(status_code=401, detail='Invalid or missing API key')
    payload = req.data
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail='data must be a JSON object mapping feature names to values')

    # Build DataFrame with a single row
    try:
        df = pd.DataFrame([payload])
        df = ensure_required_columns(df)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f'Invalid payload: {e}')

    try:
        probs = pipeline.predict_proba(df)[:, 1]
        pred = pipeline.predict(df)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Model prediction failed: {e}')

    return {
        'prediction': int(pred[0]) if hasattr(pred[0], '__int__') else pred[0],
        'probability': float(probs[0])
    }


@app.get('/predict')
async def predict_get(request: Request):
    # enforce API key first
    if API_KEY:
        key = request.headers.get('x-api-key')
        if not key or key != API_KEY:
            raise HTTPException(status_code=401, detail='Invalid or missing API key')
    # Convenience GET endpoint for quick testing via browser or query string.
    params = dict(request.query_params)
    if not params:
        raise HTTPException(status_code=400, detail='No query parameters provided. Provide feature values as query params.')

    # Try to convert values to numbers when possible
    payload = {}
    for k, v in params.items():
        try:
            if v.lower() in ('true', 'false'):
                payload[k] = 1 if v.lower() == 'true' else 0
            else:
                # try int then float
                if '.' in v:
                    payload[k] = float(v)
                else:
                    payload[k] = int(v)
        except Exception:
            # leave as string
            payload[k] = v

    # Build DataFrame and predict
    try:
        df = pd.DataFrame([payload])
        df = ensure_required_columns(df)
        probs = pipeline.predict_proba(df)[:, 1]
        pred = pipeline.predict(df)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Model prediction failed: {e}')

    return {
        'prediction': int(pred[0]) if hasattr(pred[0], '__int__') else pred[0],
        'probability': float(probs[0])
    }


@app.get('/health')
def health():
    return {'status': 'ok'}
