FROM python:3.10-slim

WORKDIR /app

# Optional: accept a MODEL_URL build arg so the model can be downloaded at build time
ARG MODEL_URL=""

# Install system deps for some wheels (optional, but helpful)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# If a MODEL_URL build-arg was provided, download the model into /app
RUN if [ -n "$MODEL_URL" ]; then \
      mkdir -p /app && curl -L -o /app/early_odor_model_time_split.joblib "$MODEL_URL" ; \
    fi

# Copy application files
COPY . /app

ENV MODEL_PATH=/app/early_odor_model_time_split.joblib

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
