<#
git_push_helper.ps1

Helper script to commit current changes and push to GitHub.
- If `gh` (GitHub CLI) is available and you're not authenticated it will prompt you to login.
- If `gh` is available it will create a private repo named `Smart-Sanitation-System` under your account
  and push the current folder as the repo. If you already have a remote `origin` it will just push.

Run this from the repository root (C:\Users\Shrads\mini):

    .\git_push_helper.ps1

#>

param(
    [string]$RepoName = "Smart-Sanitation-System",
    [string]$RemoteUrl = "", # leave empty to use gh or existing remote
    [string]$Visibility = "private" # gh repo create visibility
)

function Run-Git([string]$args) {
    git $args
}

# Ensure .git exists
if (-not (Test-Path .git)) {
    Write-Host "Initializing git repository..."
    git init
}

# Ensure model is ignored
if (-not (Select-String -Path .gitignore -Pattern "early_odor_model_time_split.joblib" -Quiet)) {
    Add-Content -Path .gitignore -Value "early_odor_model_time_split.joblib"
    git add .gitignore
    # Commit if there are changes; check exit code because PowerShell 5.1 doesn't support '||'
    git commit -m "Ignore model artifact" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "No change to commit for .gitignore"
    }
}

# Stage and commit
Write-Host "Staging changes..."
git add .
$commitOut = git commit -m "Update repo with server, Dockerfile, render manifest, docs" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Nothing to commit or commit failed. Output:`n$commitOut"
} else {
    Write-Host "Committed changes."
}

# If user provided explicit RemoteUrl, set remote
if ($RemoteUrl -ne "") {
    if (-not (git remote | Select-String -Pattern "origin" -Quiet)) {
        git remote add origin $RemoteUrl
    } else {
        git remote set-url origin $RemoteUrl
    }
    Write-Host "Remote set to $RemoteUrl"
}

# If gh is available, use it to create the repo if needed
$ghAvailable = (Get-Command gh -ErrorAction SilentlyContinue) -ne $null
if ($ghAvailable) {
    try {
        gh auth status 2>$null
    } catch {
        Write-Host "Please authenticate gh (GitHub CLI)..."
        gh auth login
    }

    # Check if origin exists
    $origin = git remote get-url origin 2>$null
    if (-not $origin) {
        Write-Host "Creating repository on GitHub using gh..."
        gh repo create $RepoName --$Visibility --source=. --remote=origin --push
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Repository created and pushed successfully."
        } else {
            Write-Host "gh repo create failed. Check output above."
        }
    } else {
        Write-Host "Remote origin already set to $origin. Pushing to origin/main..."
        git push -u origin main
    }
} else {
    # No gh; ensure origin exists
    $origin = git remote get-url origin 2>$null
    if (-not $origin) {
        Write-Host "No 'origin' remote configured and 'gh' not available."
        Write-Host "Either install GitHub CLI (gh) or provide a remote URL to push to." 
        Write-Host "To add a remote and push, run:`n    git remote add origin https://github.com/<owner>/<repo>.git`n    git push -u origin main"
    } else {
        Write-Host "Pushing to existing origin: $origin"
        git push -u origin main
    }
}

Write-Host "Done. If push succeeded, paste the GitHub repo URL here so I can continue with Render steps."