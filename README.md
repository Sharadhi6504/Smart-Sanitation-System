# Train early-odor model

Files added:

- `train_model.py` — script to train a classifier for `early_odor_buildup`.
- `requirements.txt` — Python dependencies.

Quick start (PowerShell):

1. Install dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r C:\Users\Shrads\mini\requirements.txt
```

2. Train model (example):

```powershell
python C:\Users\Shrads\mini\train_model.py \
  --input "C:\Users\Shrads\Downloads\ML\sensor_training_data.csv.gz" \
  --out-model "C:\Users\Shrads\mini\early_odor_model.joblib" \
  --out-report "C:\Users\Shrads\mini\training_report.txt"
```

3. Use the model in your application (example):

```python
import joblib
model = joblib.load(r"C:\Users\Shrads\mini\early_odor_model.joblib")
# prepare a DataFrame with the same features used during training
# then call model.predict(X_new) or model.predict_proba(X_new)
```

Notes and suggestions:
- The script trains a LogisticRegression and a RandomForest and selects the best by ROC-AUC.
- It engineers simple time features from `timestamp`. If you want additional features,
  modify `load_and_engineer` in `train_model.py`.
- For production, consider persisting preprocessing using a `ColumnTransformer` inside
  the saved pipeline (this script already embeds the preprocessor in the pipeline).

Deploy notes (Option B — keep model out of repo)
 - Upload your trained model `early_odor_model_time_split.joblib` to a private location
   (e.g., a GitHub Release or private S3 bucket) and obtain a download URL (`MODEL_URL`).
 - The provided `Dockerfile` accepts a build-time `MODEL_URL` and will download the model
   into `/app/early_odor_model_time_split.joblib` during image build. Alternatively set
   the `MODEL_URL` environment variable in Render and configure the service to use it.

Example Render setup using `MODEL_URL` (secure):
  - In the Render dashboard for your Web Service, set the environment variable `MODEL_URL`
    to the private/signed URL for the model asset and add `API_KEY` as a secret.
  - In the Render build settings, set the `MODEL_URL` build argument if required by your
    build pipeline. If Render doesn't allow build args via UI, you can modify the app
    to download the model at startup using `MODEL_URL` env var (simple change to `app.py`).

If you want, I can modify `app.py` to fetch the model at startup from `MODEL_URL` instead
of requiring it be present at build time — this is useful when using private storage with
short-lived presigned URLs.
