param(
    [string]$ZipPath = (Join-Path $PSScriptRoot 'PrewiseLeadAutomation.zip'),
    [string]$ProjectPath = 'E:\Lead_Automation'
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Get-ChildPath {
    param([string]$Root, [string]$Relative)
    $Base = [System.IO.Path]::GetFullPath($Root).TrimEnd('\')
    $Child = [System.IO.Path]::GetFullPath((Join-Path $Base $Relative))
    if (-not $Child.StartsWith($Base + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
        throw 'A path falls outside its intended folder.'
    }
    return $Child
}

function Test-ProtectedPath {
    param([string]$Relative)
    $Parts = $Relative.Replace('\', '/').Split('/')
    foreach ($Part in $Parts) {
        $Part = $Part.ToLowerInvariant()
        if ($Part -in @('.git', '.venv', '.venv-local', 'venv')) { return $true }
        if ($Part -eq '.env' -or ($Part.StartsWith('.env.') -and $Part -ne '.env.example')) {
            return $true
        }
    }
    return $Parts[0] -eq 'data'
}

function Get-ContentHash {
    param([string]$Path)
    $ReadPath = $Path
    if (-not $ReadPath.StartsWith('\\?\')) {
        if ($ReadPath.StartsWith('\\')) {
            $ReadPath = '\\?\UNC\' + $ReadPath.Substring(2)
        } else {
            $ReadPath = '\\?\' + $ReadPath
        }
    }
    $Stream = [System.IO.File]::OpenRead($ReadPath)
    $Hasher = [System.Security.Cryptography.SHA256]::Create()
    try {
        return [System.BitConverter]::ToString($Hasher.ComputeHash($Stream)).Replace('-', '')
    } finally {
        $Stream.Dispose()
        $Hasher.Dispose()
    }
}

function Get-TreeSnapshot {
    param([string]$Root)
    $Base = [System.IO.Path]::GetFullPath($Root).TrimEnd('\')
    $Snapshot = @{}
    $Pending = New-Object 'System.Collections.Generic.Stack[System.IO.DirectoryInfo]'
    $Pending.Push([System.IO.DirectoryInfo]::new($Base))
    while ($Pending.Count -gt 0) {
        $Directory = $Pending.Pop()
        if ($Directory.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            throw 'Junctions/symbolic links need manual review before transfer.'
        }
        foreach ($Item in $Directory.GetFileSystemInfos()) {
            if ($Item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
                throw 'Junctions/symbolic links need manual review before transfer.'
            }
            $Relative = $Item.FullName.Substring($Base.Length + 1).Replace('\', '/')
            if ($Item -is [System.IO.DirectoryInfo]) {
                $Snapshot['D:' + $Relative] = 'directory'
                $Pending.Push($Item)
            } else {
                $Snapshot['F:' + $Relative] = Get-ContentHash $Item.FullName
            }
        }
    }
    return $Snapshot
}

function Assert-SameSnapshot {
    param([hashtable]$Expected, [hashtable]$Actual, [string]$Label)
    if ($Expected.Count -ne $Actual.Count) { throw "$Label file/directory count changed." }
    foreach ($Key in $Expected.Keys) {
        if (-not $Actual.ContainsKey($Key) -or $Actual[$Key] -ne $Expected[$Key]) {
            throw "$Label content verification failed. Close processes modifying the project."
        }
    }
}

function Get-ProtectedSnapshot {
    param([hashtable]$Snapshot)
    $Protected = @{}
    foreach ($Key in $Snapshot.Keys) {
        if (Test-ProtectedPath $Key.Substring(2)) { $Protected[$Key] = $Snapshot[$Key] }
    }
    return $Protected
}

function Assert-LedgerCompatible {
    param([string]$SourceRoot, [string]$TargetRoot)
    $Relative = 'evaluation/results/request_ledger.json'
    $Incoming = Get-ChildPath $SourceRoot $Relative
    $Existing = Get-ChildPath $TargetRoot $Relative
    if (-not (Test-Path -LiteralPath $Existing -PathType Leaf)) { return }
    if (-not (Test-Path -LiteralPath $Incoming -PathType Leaf)) { return }
    $Old = Get-Content -LiteralPath $Existing -Raw | ConvertFrom-Json
    $New = Get-Content -LiteralPath $Incoming -Raw | ConvertFrom-Json
    if ($New.maximum -ne $Old.maximum -or $New.requests_used -lt $Old.requests_used) {
        throw 'The ZIP would reduce or change the existing evaluation request budget. Review both ledgers.'
    }
    $Reservations = @{}
    foreach ($Request in $New.requests) {
        $Key = "$($Request.variant)|$($Request.case_id)|$($Request.reserved_at_utc)"
        $Reservations[$Key] = $true
    }
    foreach ($Request in $Old.requests) {
        $Key = "$($Request.variant)|$($Request.case_id)|$($Request.reserved_at_utc)"
        if (-not $Reservations.ContainsKey($Key)) {
            throw 'The ZIP omits existing evaluation reservations. Review both ledgers before merging.'
        }
    }
}

$Lock = $null
$Stage = $null
$Backup = $null
$BackupVerified = $false
$CopyStarted = $false
$TouchedFiles = New-Object 'System.Collections.Generic.List[string]'
$CreatedDirectories = New-Object 'System.Collections.Generic.List[string]'
$ExitCode = 1

try {
    $Project = (Resolve-Path -LiteralPath $ProjectPath).ProviderPath.TrimEnd('\')
    if ($Project -eq [System.IO.Path]::GetPathRoot($Project).TrimEnd('\')) {
        throw 'ProjectPath must identify the project folder, not a drive root.'
    }
    if (-not (Test-Path -LiteralPath (Join-Path $Project '.git') -PathType Container)) {
        throw 'The target must be an existing ordinary Git checkout with a .git directory.'
    }
    $ArchivePath = (Resolve-Path -LiteralPath $ZipPath).ProviderPath
    $Parent = [System.IO.Path]::GetDirectoryName($Project)
    $Name = [System.IO.Path]::GetFileName($Project)
    $LockPath = Join-Path $Parent ('.' + $Name + '.update.lock')
    $Lock = [System.IO.File]::Open($LockPath, 'OpenOrCreate', 'ReadWrite', 'None')
    Write-Host 'Close running app servers and other processes writing to this project.'

    $StageName = '._pw_update_' + [guid]::NewGuid().ToString('N').Substring(0, 12)
    $Stage = Join-Path $Parent $StageName
    $Archive = [System.IO.Compression.ZipFile]::OpenRead($ArchivePath)
    try {
        $Seen = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
        foreach ($Entry in $Archive.Entries) {
            $EntryName = $Entry.FullName.Replace('\', '/')
            $Segments = $EntryName.TrimEnd('/').Split('/')
            if ($Segments[0] -ne 'PrewiseLeadAutomation' -or
                $Segments -contains '..' -or $Segments -contains '.' -or $Segments -contains '' -or
                $EntryName.Contains(':')) { throw 'The ZIP contains an invalid or unexpected path.' }
            foreach ($Segment in $Segments) {
                if ($Segment.EndsWith('.') -or $Segment.EndsWith(' ')) {
                    throw 'The ZIP contains a filename Windows would normalize.'
                }
            }
            if (-not $Seen.Add($EntryName.TrimEnd('/'))) { throw 'The ZIP contains duplicate paths.' }
            $Mode = ($Entry.ExternalAttributes -shr 16) -band 61440
            if ($Mode -eq 40960 -or ($Entry.ExternalAttributes -band 1024)) {
                throw 'The ZIP contains a symbolic link or reparse point.'
            }
            $null = Get-ChildPath $Stage $EntryName
            if ($Segments.Length -gt 1) {
                $Relative = ($Segments[1..($Segments.Length - 1)] -join '/')
                if (Test-ProtectedPath $Relative) { throw 'The ZIP contains protected configuration, Git or environment paths.' }
            }
        }
    } finally { $Archive.Dispose() }
    [System.IO.Directory]::CreateDirectory($Stage) | Out-Null
    [System.IO.Compression.ZipFile]::ExtractToDirectory($ArchivePath, $Stage)
    $Source = Join-Path $Stage 'PrewiseLeadAutomation'
    foreach ($Required in @('Setup.ps1', 'Start.ps1', 'pyproject.toml', 'app')) {
        if (-not (Test-Path -LiteralPath (Join-Path $Source $Required))) {
            throw 'The ZIP is missing required project files.'
        }
    }

    Write-Host 'Checking the existing project, Git metadata and protected files...'
    $Before = Get-TreeSnapshot $Project
    $ProtectedBefore = Get-ProtectedSnapshot $Before
    $Incoming = Get-TreeSnapshot $Source
    Assert-LedgerCompatible $Source $Project
    foreach ($Key in $Incoming.Keys) {
        $Relative = $Key.Substring(2)
        $Destination = Get-ChildPath $Project $Relative
        if ($Key.StartsWith('F:') -and (Test-Path -LiteralPath $Destination -PathType Container)) {
            throw 'An incoming file conflicts with an existing directory.'
        }
        if ($Key.StartsWith('D:') -and (Test-Path -LiteralPath $Destination -PathType Leaf)) {
            throw 'An incoming directory conflicts with an existing file.'
        }
        if ($Key.StartsWith('F:') -and $Relative.StartsWith('evaluation/results/') -and
            $Relative -ne 'evaluation/results/request_ledger.json' -and
            $Before.ContainsKey($Key) -and $Before[$Key] -ne $Incoming[$Key]) {
            throw 'An existing evaluation artifact differs from the ZIP. Preserve both runs and review before merging.'
        }
    }

    $Stamp = Get-Date -Format 'yyyyMMdd_HHmmss_fff'
    $Backup = Join-Path $Parent ($Name + '_backup_' + $Stamp + '_' + [guid]::NewGuid().ToString('N').Substring(0, 8))
    if ((Test-Path -LiteralPath $Backup) -or
        -not $Backup.StartsWith($Parent.TrimEnd('\') + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
        throw 'The resolved backup destination is invalid.'
    }
    Write-Host "Creating full backup: $Backup"
    $LogPath = $Backup + '.robocopy.log'
    & robocopy $Project $Backup /E /COPY:DAT /DCOPY:DAT /XJ /R:1 /W:1 /NFL /NDL /NP "/LOG:$LogPath" | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "Backup failed. See $LogPath" }
    Assert-SameSnapshot $Before (Get-TreeSnapshot $Backup) 'Backup'
    Assert-SameSnapshot $Before (Get-TreeSnapshot $Project) 'Project during backup'
    $BackupVerified = $true

    Write-Host 'Backup verified. Applying and checking the source update...'
    $CopyStarted = $true
    foreach ($Key in ($Incoming.Keys | Where-Object { $_.StartsWith('D:') } | Sort-Object Length)) {
        $Relative = $Key.Substring(2)
        $Destination = Get-ChildPath $Project $Relative
        if (-not (Test-Path -LiteralPath $Destination)) {
            $CreatedDirectories.Add($Relative)
            [System.IO.Directory]::CreateDirectory($Destination) | Out-Null
        }
    }
    foreach ($Key in ($Incoming.Keys | Where-Object { $_.StartsWith('F:') } | Sort-Object)) {
        $Relative = $Key.Substring(2)
        $TouchedFiles.Add($Relative)
        Copy-Item -LiteralPath (Get-ChildPath $Source $Relative) -Destination (Get-ChildPath $Project $Relative) -Force
    }
    $After = Get-TreeSnapshot $Project
    Assert-SameSnapshot $ProtectedBefore (Get-ProtectedSnapshot $After) 'Protected Git/configuration/environment'
    foreach ($Key in $Incoming.Keys) {
        if (-not $After.ContainsKey($Key) -or $After[$Key] -ne $Incoming[$Key]) {
            throw 'Updated source verification failed.'
        }
    }
    Write-Host 'Update passed. Existing Git, private configuration, environments and data verified.'
    Write-Host "Backup retained: $Backup"
    Write-Host "Next: Set-Location '$Project'"
    Write-Host 'Then: powershell -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1 -SkipInstall'
    Write-Host 'Demo: powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1'
    $ExitCode = 0
} catch {
    Write-Host "Update stopped: $($_.Exception.Message)" -ForegroundColor Red
    if ($CopyStarted -and $BackupVerified) {
        try {
            foreach ($Relative in $TouchedFiles) {
                $Destination = Get-ChildPath $Project $Relative
                if ($Before.ContainsKey('F:' + $Relative)) {
                    Copy-Item -LiteralPath (Get-ChildPath $Backup $Relative) -Destination $Destination -Force
                } elseif (Test-Path -LiteralPath $Destination -PathType Leaf) {
                    Remove-Item -LiteralPath $Destination -Force
                }
            }
            $Directories = $CreatedDirectories.ToArray()
            [array]::Reverse($Directories)
            foreach ($Relative in $Directories) {
                $Destination = Get-ChildPath $Project $Relative
                if (Test-Path -LiteralPath $Destination) { [System.IO.Directory]::Delete($Destination, $false) }
            }
            Assert-SameSnapshot $Before (Get-TreeSnapshot $Project) 'Rollback'
            Write-Host 'Original project restored from the verified backup.'
        } catch {
            Write-Host 'Automatic restore could not finish. Keep the backup and restore it manually.' -ForegroundColor Red
        }
    }
    if ($Backup) { Write-Host "Backup location: $Backup" }
} finally {
    if ($Lock) { $Lock.Dispose() }
    if ($Stage -and (Test-Path -LiteralPath $Stage)) {
        $ResolvedParent = [System.IO.Path]::GetFullPath($Parent).TrimEnd('\') + '\'
        $ResolvedStage = [System.IO.Path]::GetFullPath($Stage)
        if ($ResolvedStage.StartsWith($ResolvedParent, [System.StringComparison]::OrdinalIgnoreCase) -and
            [System.IO.Path]::GetDirectoryName($ResolvedStage).TrimEnd('\') -eq $Parent.TrimEnd('\') -and
            [System.IO.Path]::GetFileName($ResolvedStage) -eq $StageName) {
            try { Remove-Item -LiteralPath $ResolvedStage -Recurse -Force } catch {
                Write-Host "Temporary extraction retained: $ResolvedStage"
            }
        }
    }
}
exit $ExitCode
