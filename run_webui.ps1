# Launch MajorAgent Studio (Windows PowerShell)
# Usage:
#   .\run_webui.ps1
#   $env:DECK_MOCK="1"; .\run_webui.ps1
# If script execution is blocked:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\run_webui.ps1
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$candidates = @()

if ($env:DECK_PYTHON) { $candidates += $env:DECK_PYTHON }

$py = Get-Command python -ErrorAction SilentlyContinue
if ($py -and $py.Source -notmatch "WindowsApps") { $candidates += $py.Source }

$py3 = Get-Command py -ErrorAction SilentlyContinue
if ($py3) { $candidates += $py3.Source }

# Fallback: the Python bundled with the local DSH runtime.
$candidates += "C:\Users\$env:USERNAME\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"

$python = $null
foreach ($candidate in $candidates) {
    if ($candidate -and (Test-Path $candidate)) {
        $python = $candidate
        break
    }
}

if (-not $python) {
    Write-Error "Python not found. Install Python 3.9+ or set DECK_PYTHON to python.exe."
}

Write-Host "Using Python: $python"
& $python (Join-Path $root "src\webapp.py")
