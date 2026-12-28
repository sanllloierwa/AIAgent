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
$firstExisting = $null
$hasPptx = $false

# An explicit DECK_PYTHON always wins. Otherwise prefer an interpreter that can
# already import python-pptx so the new PPTX export works out of the box; fall
# back to the first available interpreter when none has it.
if ($env:DECK_PYTHON -and (Test-Path $env:DECK_PYTHON)) {
    $python = $env:DECK_PYTHON
    try {
        & $python -c "import pptx" *> $null
        if ($LASTEXITCODE -eq 0) { $hasPptx = $true }
    } catch {
        # The warning below will explain the missing optional dependency.
    }
}
if (-not $python) {
    foreach ($candidate in $candidates) {
        if (-not $candidate -or -not (Test-Path $candidate)) { continue }
        if (-not $firstExisting) { $firstExisting = $candidate }
        try {
            & $candidate -c "import pptx" *> $null
            if ($LASTEXITCODE -eq 0) {
                $python = $candidate
                $hasPptx = $true
                break
            }
        } catch {
            # Ignore broken or non-Python candidates and keep looking.
        }
    }
}
if (-not $python) { $python = $firstExisting }

if (-not $python) {
    Write-Error "Python not found. Install Python 3.9+ or set DECK_PYTHON to python.exe."
}

if ($hasPptx) {
    Write-Host "Using Python (PPTX export ready): $python"
} else {
    Write-Host "Using Python: $python"
    Write-Host "python-pptx not found; HTML export works, but PPTX export needs: python -m pip install python-pptx"
}
& $python (Join-Path $root "src\webapp.py")
