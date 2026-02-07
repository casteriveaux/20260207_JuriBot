# Workaround for azd provision / Bicep build failing when Windows username has a space
# (e.g. "Ivan Gahiire" -> 'C:\Users\Ivan' is not recognized as an internal or external command)
# This script sets USERPROFILE (and related vars) to the 8.3 short path for this process, then runs azd up.

$ErrorActionPreference = 'Stop'

try {
    $fso = New-Object -ComObject Scripting.FileSystemObject
    $shortProfile = $fso.GetFolder($env:USERPROFILE).ShortPath
} catch {
    Write-Error "Could not get short path for USERPROFILE. Run in PowerShell as Administrator or use the manual workaround in SETUP.md."
    exit 1
}

# Optional: use short paths for APPDATA/LOCALAPPDATA if they contain spaces (same user folder)
$shortAppData = $null
$shortLocalAppData = $null
if ($env:APPDATA -and $env:APPDATA.StartsWith($env:USERPROFILE)) {
    try {
        $shortAppData = $fso.GetFolder($env:APPDATA).ShortPath
    } catch { }
}
if ($env:LOCALAPPDATA -and $env:LOCALAPPDATA.StartsWith($env:USERPROFILE)) {
    try {
        $shortLocalAppData = $fso.GetFolder($env:LOCALAPPDATA).ShortPath
    } catch { }
}

Write-Host "Using short path for this run: USERPROFILE=$shortProfile" -ForegroundColor Cyan
$env:USERPROFILE = $shortProfile
if ($shortAppData) { $env:APPDATA = $shortAppData; Write-Host "  APPDATA=$shortAppData" -ForegroundColor Cyan }
if ($shortLocalAppData) { $env:LOCALAPPDATA = $shortLocalAppData; Write-Host "  LOCALAPPDATA=$shortLocalAppData" -ForegroundColor Cyan }

# Run azd up with any arguments passed through (e.g. --no-prompt)
& azd up @args
