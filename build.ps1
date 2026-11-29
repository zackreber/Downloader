$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$taskPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $taskPython)) {
    throw 'Create .venv with Python 3.11+ and install requirements-dev.txt first.'
}
function Invoke-CheckedPython {
    $taskErrorAction = $ErrorActionPreference
    try {
        # Windows PowerShell treats native stderr as ErrorRecord when redirected.
        # PyInstaller logs INFO to stderr; only the exit code indicates failure.
        $ErrorActionPreference = 'Continue'
        & $taskPython @args 2>&1 | ForEach-Object { Write-Output "$_" }
        $taskExitCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $taskErrorAction
    }
    if ($taskExitCode -ne 0) { throw "Python command failed: $args" }
}
Invoke-CheckedPython scripts/prepare_tools.py
Invoke-CheckedPython -m ruff check .
Invoke-CheckedPython -m ruff format --check .
Invoke-CheckedPython -m pytest -q
Invoke-CheckedPython scripts/collect_licenses.py
Invoke-CheckedPython -m PyInstaller --noconfirm --clean Downloader.spec
$env:VD_FROZEN_EXE = Join-Path $PSScriptRoot 'dist\downloader.exe'
try {
    Invoke-CheckedPython -m pytest -q tests_frozen
    Invoke-CheckedPython scripts/smoke_frozen.py $env:VD_FROZEN_EXE
} finally {
    Remove-Item Env:\VD_FROZEN_EXE -ErrorAction SilentlyContinue
}
Write-Output 'Validated standalone application: dist\downloader.exe'
