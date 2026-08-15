# 🚿 Smart Sanitation System — Early Odor Detection

An end-to-end Machine Learning and IoT solution designed to monitor sanitation environments and predict `early_odor_buildup` using sensor telemetry.

---

## 📌 Key Features

* **Early Odor Detection:** Machine Learning model trained to predict odor buildup before it becomes severe.
* **Automated Model Selection:** Evaluates multiple algorithms (such as Logistic Regression and Random Forest) using ROC-AUC metrics to select the best performer.
* **Feature Engineering:** Extracts time-based features from timestamped sensor telemetry to boost accuracy.
* **Production Pipeline:** Encapsulates preprocessors and model estimators into a single reusable pipeline.
* **Cloud & Container Ready:** Configured for light repository size by pulling model artifacts dynamically during Docker builds or deployment (e.g., Render).

---

## 🛠️ Project Structure

* `train_model.py` — Script to load data, engineer time features, evaluate models, and export the top pipeline.
* `app.py` — Inference script / API entry point for serving predictions.
* `requirements.txt` — Project dependencies.

---

## 🚀 Getting Started

### 1. Install Dependencies
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

```

### 2. Train the Model

Run the training script by supplying your data paths:

```powershell
python train_model.py \
  --input "data/sensor_training_data.csv.gz" \
  --out-model "early_odor_model.joblib" \
  --out-report "training_report.txt"

```

### 3. Run Inference

To use the trained model inside your application:

```python
import joblib

# Load pipeline (includes preprocessing steps)
model = joblib.load("early_odor_model.joblib")

# Pass a DataFrame with matching telemetry features
predictions = model.predict(X_new)
probabilities = model.predict_proba(X_new)

```

---

## 🐳 Deployment (Docker & Render)

To avoid storing large binary model files in the git repository, models are fetched securely at runtime or build time.

* **Environment Setup:** Set the `MODEL_URL` environment variable to point to your hosted `.joblib` model file (e.g., GitHub Release asset or S3 bucket).
* **API Security:** Define an `API_KEY` secret variable in your host environment to secure your endpoints.
* **Docker / Cloud Build:** Ensure your deployment container fetches `MODEL_URL` during startup or image construction to serve inference seamlessly.

```

```
