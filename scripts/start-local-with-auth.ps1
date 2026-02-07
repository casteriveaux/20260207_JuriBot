# Start the app locally with auth (and optional Cosmos) for testing.
# Run from repo root. Requires: (1) azd env with Search/OpenAI etc., (2) .env.auth.local with auth vars.
#
# Setup:
#   1. Copy .env.auth.local.example to .env.auth.local and fill in Entra ID values.
#   2. Ensure you have run .\app\start.ps1 at least once (venv + frontend build).
#   3. Run: .\scripts\start-local-with-auth.ps1

$ErrorActionPreference = "Stop"
$scriptDir = $PSScriptRoot
$repoRoot = (Get-Item $scriptDir).Parent.FullName
if (-not (Test-Path (Join-Path $repoRoot "app"))) {
    Write-Host "Run this script from the repo root (e.g. D:\...\RAG Python AI Chat App). Script dir: $scriptDir, repo: $repoRoot"
    exit 1
}
Set-Location $repoRoot

Write-Host "Loading azd environment..."
$azdOk = $false
try {
    foreach ($line in (& azd env get-values 2>$null)) {
        if ($line -match "([^=]+)=(.*)") {
            $key = $matches[1]
            $value = $matches[2] -replace '^"|"$'
            Set-Item -Path "env:\$key" -Value $value -ErrorAction SilentlyContinue
        }
    }
    if ($LASTEXITCODE -eq 0) { $azdOk = $true }
} catch {}
if (-not $azdOk) {
    Write-Host "Warning: azd env get-values failed or not run. Ensure Azure/azd env is set if you use it."
}

$envFile = Join-Path $repoRoot ".env.auth.local"
if (Test-Path $envFile) {
    Write-Host "Loading .env.auth.local..."
    foreach ($line in (Get-Content $envFile -Encoding UTF8)) {
        $line = $line.Trim()
        if ($line -eq "" -or $line.StartsWith("#")) { continue }
        if ($line -match "^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$") {
            $key = $matches[1]
            $value = $matches[2].Trim()
            $value = $value -replace '^"|"$'
            if ($value -eq "" -and $key -match "SECRET|PASSWORD|KEY") { continue }
            Set-Item -Path "env:\$key" -Value $value -ErrorAction SilentlyContinue
        }
    }
} else {
    Write-Host ""
    Write-Host "No .env.auth.local found. Copy .env.auth.local.example to .env.auth.local and set:"
    Write-Host "  AZURE_USE_AUTHENTICATION, AZURE_CLIENT_APP_ID, AZURE_SERVER_APP_ID,"
    Write-Host "  AZURE_SERVER_APP_SECRET, AZURE_TENANT_ID, AZURE_AUTH_TENANT_ID"
    Write-Host ""
    exit 1
}

if ($env:AZURE_USE_AUTHENTICATION -ne "true") {
    Write-Host "AZURE_USE_AUTHENTICATION is not 'true'. Set it in .env.auth.local to enable login."
}
if ($env:USE_CHAT_HISTORY_COSMOS -eq "true") {
    if (-not $env:AZURE_COSMOSDB_ACCOUNT) {
        Write-Host "USE_CHAT_HISTORY_COSMOS is true but AZURE_COSMOSDB_ACCOUNT is not set. Chat history will be disabled."
    }
}

$appDir = Join-Path $repoRoot "app"
$venvPython = Join-Path $appDir ".venv\Scripts\python.exe"
if (Test-Path "/usr") { $venvPython = Join-Path $appDir ".venv/bin/python" }
if (-not (Test-Path $venvPython)) {
    Write-Host "Run .\app\start.ps1 once to create the virtual environment and build the frontend."
    exit 1
}

$port = 50505
# Re-apply .env.auth.local so it overrides any azd env vars before starting the backend
if (Test-Path $envFile) {
    foreach ($line in (Get-Content $envFile -Encoding UTF8)) {
        $line = $line.Trim()
        if ($line -eq "" -or $line.StartsWith("#")) { continue }
        if ($line -match "^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$") {
            $k = $matches[1]; $v = $matches[2].Trim() -replace '^"|"$'
            if ($v -eq "" -and $k -match "SECRET|PASSWORD|KEY") { continue }
            Set-Item -Path "env:\$k" -Value $v -ErrorAction SilentlyContinue
        }
    }
}
Write-Host ""
Write-Host "Starting backend with auth at http://localhost:$port"
Set-Location (Join-Path $appDir "backend")
# Note: --reload is intentionally omitted because the workspace path contains spaces
# ("D:\Software Builds\...") and the reload file-watcher splits the path at the space,
# crashing the server. Restart the script manually after code changes.
& $venvPython -m quart --app main:app run --port $port --host localhost
