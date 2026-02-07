# set the parent of the script as the current location.
Set-Location $PSScriptRoot

Write-Host ""
Write-Host "Loading azd .env file from current environment"
Write-Host ""

foreach ($line in (& azd env get-values)) {
    if ($line -match "([^=]+)=(.*)") {
        $key = $matches[1]
        $value = $matches[2] -replace '^"|"$'
        Set-Item -Path "env:\$key" -Value $value
    }
}

if ($LASTEXITCODE -ne 0) {
    Write-Host "Failed to load environment variables from azd environment"
    exit $LASTEXITCODE
}


Write-Host 'Creating python virtual environment ".venv"'
# Prefer Python 3.12 or 3.11 so packages like jiter have pre-built wheels (Python 3.14 often needs Rust to build)
$pythonExe = $null
$tryOrder = @(
    { & py -3.12 -c "import sys; print(sys.executable)" 2>$null },
    { & py -3.11 -c "import sys; print(sys.executable)" 2>$null },
    { (Get-Command python -ErrorAction SilentlyContinue).Source },
    { (Get-Command python3 -ErrorAction SilentlyContinue).Source }
)
foreach ($getPy in $tryOrder) {
    try {
        $result = & $getPy
        if ($result -is [string]) {
            $path = $result.Trim()
        } else {
            $first = $result | Select-Object -First 1
            $path = if ($first) { $first.ToString().Trim() } else { $null }
        }
        if ($path -and (Test-Path $path)) { $pythonExe = $path; break }
    } catch {}
}
if (-not $pythonExe) {
    Write-Host "No Python found. Install Python 3.11 or 3.12 (recommended) or 3.10+."
    exit 1
}
Write-Host "Using: $pythonExe"
$venvDir = Join-Path (Get-Location) ".venv"
$venvPythonPath = "$venvDir/scripts/python.exe"
if (Test-Path -Path "/usr") { $venvPythonPath = "$venvDir/bin/python" }
$reuseVenv = $false
if (Test-Path $venvDir) {
    if (Test-Path $venvPythonPath) {
        try {
            $existingPy = & $venvPythonPath -c "import sys; print(sys.executable)" 2>$null
            if ($existingPy -and ($existingPy.Trim() -eq $pythonExe)) {
                Write-Host "Reusing existing .venv (same Python)."
                $reuseVenv = $true
            }
        } catch {}
    }
    if (-not $reuseVenv) {
        Write-Host "Removing existing .venv to use the selected Python."
        Remove-Item -Recurse -Force $venvDir
    }
}
if (-not $reuseVenv) {
    $proc = Start-Process -FilePath $pythonExe -ArgumentList "-m venv .venv" -Wait -NoNewWindow -PassThru
    if ($proc.ExitCode -ne 0) {
        Write-Host "Failed to create virtual environment"
        exit $proc.ExitCode
    }
}

Write-Host ""
Write-Host "Restoring backend python packages"
Write-Host ""

$directory = Get-Location
if (-not $venvPythonPath) {
    $venvPythonPath = "$directory/.venv/scripts/python.exe"
    if (Test-Path -Path "/usr") { $venvPythonPath = "$directory/.venv/bin/python" }
}

$proc = Start-Process -FilePath $venvPythonPath -ArgumentList "-m pip install -r backend/requirements.txt" -Wait -NoNewWindow -PassThru
if ($proc.ExitCode -ne 0) {
    Write-Host "Failed to restore backend python packages"
    exit $proc.ExitCode
}

Write-Host ""
Write-Host "Restoring frontend npm packages"
Write-Host ""
Set-Location ./frontend
npm install
if ($LASTEXITCODE -ne 0) {
    Write-Host "Failed to restore frontend npm packages"
    exit $LASTEXITCODE
}

Write-Host ""
Write-Host "Building frontend"
Write-Host ""
npm run build
if ($LASTEXITCODE -ne 0) {
    Write-Host "Failed to build frontend"
    exit $LASTEXITCODE
}

Write-Host ""
Write-Host "Starting backend"
Write-Host ""
Set-Location ../backend

$port = 50505
$hostname = "localhost"
$proc = Start-Process -FilePath $venvPythonPath -ArgumentList "-m quart --app main:app run --port $port --host $hostname --reload" -Wait -NoNewWindow -PassThru
if ($proc.ExitCode -ne 0) {
    Write-Host "Failed to start backend"
    exit $proc.ExitCode
}
