param(
    [string]$PythonExecutable,
    [switch]$SkipInstall
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

function Test-SupportedPython {
    param([string]$Executable)
    if (-not $Executable) { return $false }
    try {
        & $Executable -c "import sys; sys.exit(0 if sys.version_info[:2] in ((3,11),(3,12)) else 1)" 2>$null
        return $LASTEXITCODE -eq 0
    } catch {
        return $false
    }
}

try {
    $ProjectPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-SupportedPython $ProjectPython)) {
        $EnvironmentFolder = '.venv'
        if (Test-Path -LiteralPath (Join-Path $PSScriptRoot '.venv')) {
            $EnvironmentFolder = '.venv-local'
            Write-Host 'The copied environment belongs to another computer. Using a local environment.'
        }
        $ProjectPython = Join-Path $PSScriptRoot "$EnvironmentFolder\Scripts\python.exe"
        if (-not (Test-SupportedPython $ProjectPython)) {
            if (Test-Path -LiteralPath (Join-Path $PSScriptRoot $EnvironmentFolder)) {
                throw "The $EnvironmentFolder environment is unavailable. See docs/beginner_setup.md for recovery."
            }
            $BasePython = $PythonExecutable
            if (-not $BasePython -and (Get-Command py -ErrorAction SilentlyContinue)) {
                foreach ($Version in @('-3.12', '-3.11')) {
                    try {
                        $Candidate = & py $Version -c 'import sys; print(sys.executable)' 2>$null
                        if ($LASTEXITCODE -eq 0 -and (Test-SupportedPython $Candidate)) {
                            $BasePython = $Candidate
                            break
                        }
                    } catch { }
                }
            }
            if (-not $BasePython -and (Get-Command python -ErrorAction SilentlyContinue)) {
                $BasePython = (Get-Command python).Source
            }
            if (-not (Test-SupportedPython $BasePython)) {
                throw 'Install Python 3.12 or 3.11, reopen PowerShell, then run Setup.ps1 again. See docs/beginner_setup.md.'
            }
            & $BasePython -m venv $EnvironmentFolder
            if ($LASTEXITCODE -ne 0) { throw 'Python could not create the project environment.' }
        }
    }

    if (-not $SkipInstall) {
        Write-Host 'Installing the project and development dependencies. Internet access is required.'
        & $ProjectPython -m pip install -e '.[dev]' --disable-pip-version-check
        if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed. Check internet access and retry Setup.ps1.' }
    }
    if (-not (Test-Path -LiteralPath '.env')) {
        Copy-Item -LiteralPath '.env.example' -Destination '.env'
        Write-Host 'Created private local configuration with the fake provider default.'
    }
    & $ProjectPython -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Dependency checks failed. Run Setup.ps1 again with internet access.' }
    & $ProjectPython -c "import fastapi, sqlalchemy; from app.domain.models import Qualification; print('Application imports passed.')"
    if ($LASTEXITCODE -ne 0) { throw 'Application import verification failed.' }
    & $ProjectPython evaluation/validate_dataset.py
    if ($LASTEXITCODE -ne 0) { throw 'The frozen dataset failed validation.' }
    Write-Host ''
    Write-Host 'Setup passed. Run .\Start.ps1 for the offline demonstration.'
    Write-Host 'Run .\Start.ps1 -Mode Api for Swagger, or .\Start.ps1 -Mode Tests for verification.'
    exit 0
} catch {
    Write-Host "Setup stopped: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
