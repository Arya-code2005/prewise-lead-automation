param(
    [ValidateSet('Demo', 'Api', 'Tests')]
    [string]$Mode = 'Demo',
    [switch]$NonInteractive,
    [ValidateRange(1024, 65535)]
    [int]$Port = 8000
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

try {
    $ProjectPython = $null
    foreach ($EnvironmentFolder in @('.venv', '.venv-local')) {
        $Candidate = Join-Path $PSScriptRoot "$EnvironmentFolder\Scripts\python.exe"
        if (-not (Test-Path -LiteralPath $Candidate)) { continue }
        try {
            & $Candidate -c 'import sys; sys.exit(0)' 2>$null
            if ($LASTEXITCODE -eq 0) { $ProjectPython = $Candidate; break }
        } catch { }
    }
    if (-not $ProjectPython) { throw 'Run .\Setup.ps1 first. See docs/beginner_setup.md.' }
    if ($Mode -eq 'Api') {
        Write-Host "Open http://127.0.0.1:$Port/demo after startup. Press Ctrl+C to stop."
        & $ProjectPython -m uvicorn app.main:app --host 127.0.0.1 --port $Port
        exit $LASTEXITCODE
    }
    if ($Mode -eq 'Tests') {
        & $ProjectPython -m pytest -q
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & $ProjectPython -m ruff check .
        exit $LASTEXITCODE
    }
    Write-Host 'Offline demonstration using FakeLLMClient and simulated messages/meetings.'
    $DemoOutput = & $ProjectPython -m scripts.demo --scenario all
    if ($LASTEXITCODE -ne 0) { throw 'Demonstration failed. Run the test mode and inspect its result.' }
    $Demo = ($DemoOutput -join "`n") | ConvertFrom-Json
    $Demo.results | ForEach-Object {
        [pscustomobject]@{
            Scenario = $_.scenario
            Score = $_.crm.classification
            Points = $_.crm.numeric_score
            Route = $_.route
            Status = $_.crm.status
            DuplicateActions = $_.replay_created_actions
        }
    } | Format-Table -AutoSize | Out-Host
    $SummaryPath = $Demo.database_url -replace '^sqlite:///', ''
    $EvidenceFolder = [System.IO.Path]::GetDirectoryName($SummaryPath)
    Write-Host "Full persisted evidence: $EvidenceFolder\summary.json"
    if (-not $NonInteractive) {
        $Hot = $Demo.results | Where-Object { $_.scenario -eq 'hot' }
        $Invitation = $Hot.crm.actions[0].message | ConvertFrom-Json
        Write-Host 'Select a simulated consultation slot as the customer.'
        for ($Index = 0; $Index -lt $Invitation.offered_slots.Count; $Index++) {
            Write-Host "$($Index + 1). $($Invitation.offered_slots[$Index])"
        }
        $Selection = Read-Host 'Enter a slot number, or press Enter to finish without booking'
        if ($Selection) {
            $SelectedNumber = 0
            if (-not [int]::TryParse($Selection, [ref]$SelectedNumber) -or
                $SelectedNumber -lt 1 -or $SelectedNumber -gt $Invitation.offered_slots.Count) {
                throw 'Choose one of the offered slot numbers.'
            }
            & $ProjectPython -m scripts.demo --database-url $Demo.database_url --lead-id $Hot.crm.lead_id --select-slot $Invitation.offered_slots[$SelectedNumber - 1]
            exit $LASTEXITCODE
        }
    }
    exit 0
} catch {
    Write-Host "Start stopped: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
