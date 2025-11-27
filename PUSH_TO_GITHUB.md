# Push the repo to GitHub — Quick Steps (PowerShell)

This file contains minimal, copy-paste PowerShell commands to prepare and push this repository to GitHub, and to upload the model artifact to S3 or GitHub Releases. Do NOT commit your model artifact (`early_odor_model_time_split.joblib`) into the repo.

1) Ensure the model is not committed

```powershell
# If you previously added the model to git, remove it from the index and add to .gitignore
git rm --cached early_odor_model_time_split.joblib  # safe if it exists in index
Add-Content -Path .gitignore -Value "early_odor_model_time_split.joblib"
git add .gitignore
git commit -m "Ignore model artifact"
```

2) Initialize and commit the repo (if not already)

```powershell
# Initialize repo (skip if already a git repo)
git init
git add .
git commit -m "Initial commit: model server, Dockerfile, render manifest"
git branch -M main
```

3A) Create a GitHub repo and push using GitHub CLI (`gh`) — recommended

```powershell
# Login if needed
gh auth login
# Create private repo and push current dir. Replace owner/name if desired.
gh repo create Sharadhi6504/Smart-Sanitation-System --private --source=. --remote=origin --push
```

3B) Or push to an existing GitHub repo (manual remote)

```powershell
# Replace <owner> and <repo> with your repo
git remote add origin https://github.com/<owner>/<repo>.git
git push -u origin main
```

4) Upload the model artifact and get `MODEL_URL`

- Preferred (S3 presigned URL — secure):

```powershell
# Upload (assumes AWS CLI configured)
aws s3 cp .\early_odor_model_time_split.joblib s3://my-bucket/models/early_odor_model_time_split.joblib
# Create a presigned URL valid 7 days (604800 seconds)
aws s3 presign s3://my-bucket/models/early_odor_model_time_split.joblib --expires-in 604800
# Copy the printed URL; this is your MODEL_URL
```

- Alternative (GitHub Release — public):

```powershell
# Create release and upload using GitHub CLI
gh release create v1.0.0 --title "Model v1.0.0" --notes "Early odor model"
gh release upload v1.0.0 .\early_odor_model_time_split.joblib
# Public URL: https://github.com/<owner>/<repo>/releases/download/v1.0.0/early_odor_model_time_split.joblib
```

5) Configure Render (after repo is on GitHub)

- In the Render dashboard, create a new Web Service and connect the repo.
- Set Environment Variables in Render:
  - `MODEL_URL` = the presigned S3 URL (or GitHub release URL)
  - `API_KEY` = your secret API key (random string)
- We included a `buildCommand` in `render.yaml` that runs:

```
curl -sSL "$MODEL_URL" -o early_odor_model_time_split.joblib || true
```

This will download the model into the repo root before Render builds the Docker image. If you prefer, you can set the same command in Render's UI build settings.

6) Local Docker test (optional)

```powershell
# Build locally, passing MODEL_URL as a build arg
docker build --build-arg MODEL_URL="https://..." -t smart-sanitation:latest .
# Run the image (set API_KEY)
docker run -p 8000:8000 --env API_KEY="sharadhi" smart-sanitation:latest
```

7) Verify endpoint (replace <RENDER_URL> and <API_KEY>)

```powershell
# Using curl
curl -X POST "https://<RENDER_URL>/predict" -H "x-api-key: <API_KEY>" -H "Content-Type: application/json" -d '{"data": {"air_ppm": 1350}}'

# Or use the included local client
.\.venv\Scripts\python .\predict_example.py --air_ppm 1350 --key "<API_KEY>" --url "https://<RENDER_URL>"
```

Security notes:
- Prefer S3 presigned URLs for private models. Keep TTL short and rotate as needed.
- Do not commit the model file to git. Use `.gitignore` to prevent accidental commits.
- Store `API_KEY` as a secret in Render; rotate periodically.

If you want, I can also:
- Commit this file for you and push to the repo (I will need repo remote or gh access), or
- Run a local Docker build here using a `MODEL_URL` you provide to validate the Dockerfile behavior.

```
