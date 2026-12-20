[CmdletBinding()]
param(
    [string]$Source,
    [string]$Dest,
    [string]$ReferenceSource,
    [switch]$All,
    [switch]$Yes,
    [switch]$NoRequests,
    [switch]$KeepLegacy,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$SkillName = "sunshine-security"
$DefaultZip = "https://github.com/dragonmainsky/sunshine-security/archive/refs/heads/main.zip"
$Obsolete = @(
    "scripts\ctfd_common.py",
    "scripts\fetch_ctf.py",
    "scripts\submit_flag.py",
    "references\TRAINING.md",
    "scripts\check_training_links.py"
)
$script:TempDirs = @()
$script:PyExe = $null
$script:PyPrefix = @()
if ($env:CTF_BACKUP_DIR) {
    $BackupRoot = $env:CTF_BACKUP_DIR
} else {
    $BackupRoot = Join-Path $HOME ".sunshine-security\backups"
}

function Write-Step([string]$Message) {
    Write-Host "[install] $Message"
}

function New-TempDir {
    $dir = Join-Path ([System.IO.Path]::GetTempPath()) ("ctf-install-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $dir | Out-Null
    $script:TempDirs += $dir
    return $dir
}

function Assert-SkillSource([string]$Dir) {
    $skill = Join-Path $Dir "SKILL.md"
    if (-not (Test-Path -LiteralPath $skill)) {
        throw "source has no SKILL.md: $Dir"
    }
    $ctf = Join-Path $Dir "scripts\ctf.py"
    if (-not (Test-Path -LiteralPath $ctf)) {
        throw "source is missing scripts/ctf.py: $Dir"
    }
    $skillText = Get-Content -LiteralPath $skill -Raw
    $skillMatch = [regex]::Match($skillText, '(?m)^\s*version:\s*"?(\d+\.\d+\.\d+)"?\s*$')
    if (-not $skillMatch.Success) {
        throw "source SKILL.md has no semver version: $Dir"
    }
    $ctfText = Get-Content -LiteralPath $ctf -Raw
    $ctfMatch = [regex]::Match($ctfText, '(?m)^VERSION = "(\d+\.\d+\.\d+)"\s*$')
    if (-not $ctfMatch.Success) {
        throw "source scripts/ctf.py has no semver VERSION: $Dir"
    }
    $skillVer = $skillMatch.Groups[1].Value
    $ctfVer = $ctfMatch.Groups[1].Value
    if ($skillVer -ne $ctfVer) {
        throw "source version mismatch (SKILL.md $skillVer vs ctf.py $ctfVer): $Dir"
    }
}

function Resolve-SkillSource([string]$Path) {
    if (-not $Path) {
        $tmp = New-TempDir
        $zip = Join-Path $tmp "main.zip"
        Write-Step "downloading $DefaultZip"
        Invoke-WebRequest -UseBasicParsing -Uri $DefaultZip -OutFile $zip
        $Path = $zip
    }

    if ((Test-Path -LiteralPath $Path -PathType Leaf) -and ($Path -match '\.zip$')) {
        $tmp = New-TempDir
        $expanded = Join-Path $tmp "expanded"
        Write-Step "expanding $Path"
        Expand-Archive -LiteralPath $Path -DestinationPath $expanded -Force
        $hit = Get-ChildItem -LiteralPath $expanded -Recurse -File -Filter "SKILL.md" |
            Select-Object -First 1
        if (-not $hit) { throw "SKILL.md not found in $Path" }
        $dir = $hit.Directory.FullName
        Assert-SkillSource $dir
        return $dir
    }

    if (-not (Test-Path -LiteralPath $Path -PathType Container)) {
        throw "source not found: $Path"
    }
    $full = (Resolve-Path -LiteralPath $Path).Path
    Assert-SkillSource $full
    return $full
}

function Get-SkillTargets {
    $candidates = @(
        (Join-Path $HOME ".config\opencode\skills"),
        (Join-Path $HOME ".claude\skills"),
        (Join-Path (Get-Location).Path ".opencode\skills")
    )
    if ($Dest) { return @($Dest) }
    if ($All) { return $candidates }
    $existing = @($candidates | Where-Object {
        Test-Path -LiteralPath $_ -PathType Container
    })
    if ($existing.Count -gt 0) { return $existing }
    return @($candidates[0])
}

function Copy-SkillTree([string]$From, [string]$To) {
    $skip = @(".git", ".superpowers", "tests", "docs", "__pycache__")
    New-Item -ItemType Directory -Path $To -Force | Out-Null
    Get-ChildItem -LiteralPath $From -Force | Where-Object {
        $skip -notcontains $_.Name
    } | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $To -Recurse -Force
    }
    Get-ChildItem -LiteralPath $To -Recurse -Force -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    Get-ChildItem -LiteralPath $To -Recurse -Force -File -Filter "*.pyc" -ErrorAction SilentlyContinue |
        Remove-Item -Force -ErrorAction SilentlyContinue
    foreach ($rel in @("rust\sunshine-tool\target", "templates\rust-solver\target")) {
        $build = Join-Path $To $rel
        if (Test-Path -LiteralPath $build) {
            Remove-Item -LiteralPath $build -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

function Remove-Obsolete([string]$Installed) {
    foreach ($rel in $Obsolete) {
        $p = Join-Path $Installed $rel
        if (Test-Path -LiteralPath $p) {
            Remove-Item -LiteralPath $p -Force
            Write-Step "removed obsolete $rel"
        }
    }
}

function Find-Python {
    $script:PyFoundVersion = $null
    $candidates = @(
        @{ Exe = "python"; Prefix = @() },
        @{ Exe = "python3"; Prefix = @() },
        @{ Exe = "py"; Prefix = @("-3") },
        @{ Exe = "py"; Prefix = @("-3.10") }
    )
    foreach ($candidate in $candidates) {
        $cmd = Get-Command $candidate.Exe -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        if ($cmd.Source -match '\\WindowsApps\\') { continue }
        $prefix = @($candidate.Prefix)
        $out = & $cmd.Source @prefix -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -ne 0) { continue }
        $ver = @($out | Where-Object { $_ -match '^\d+\.\d+$' } | Select-Object -First 1)
        if ($ver.Count -eq 0) { continue }
        $ver = [string]$ver[0]
        if ([version]$ver -ge [version]"3.10") {
            $script:PyExe = $cmd.Source
            $script:PyPrefix = $prefix
            return $true
        }
        $script:PyFoundVersion = $ver
    }
    return $false
}

function Invoke-Python([string[]]$ArgList) {
    & $script:PyExe @script:PyPrefix @ArgList
}

function Test-Requests {
    & $script:PyExe @script:PyPrefix -c "import requests" *> $null
    return ($LASTEXITCODE -eq 0)
}

try {
    if (-not (Find-Python)) {
        if ($script:PyFoundVersion) {
            throw "Python 3.10+ required (found $script:PyFoundVersion)"
        }
        throw "Python 3.10+ not found (python, python3, or py -3)"
    }

    $sourceDir = Resolve-SkillSource $Source
    $targets = Get-SkillTargets

    Write-Step "source: $sourceDir"
    foreach ($target in $targets) {
        $installed = Join-Path $target $SkillName
        $backup = $null
        $legacy = Join-Path $target "ctf-skill-by-sunshine"
        if (Test-Path -LiteralPath $legacy) {
            if (-not $KeepLegacy) {
                throw "legacy ctf-skill-by-sunshine detected: duplicate triggers. Remove it or rerun with -KeepLegacy."
            }
            Write-Step "legacy ctf-skill-by-sunshine kept (-KeepLegacy): $legacy"
        }
        if ($DryRun) {
            Write-Step "DRY: create $target"
            if (Test-Path -LiteralPath $installed) {
                Write-Step "DRY: backup $installed -> $BackupRoot"
            }
            if (Test-Path -LiteralPath (Join-Path $installed "references\lessons\auto")) {
                Write-Step "DRY: preserve references\lessons\auto"
            }
            Write-Step "DRY: install $installed"
            continue
        }

        New-Item -ItemType Directory -Path $target -Force | Out-Null
        if (Test-Path -LiteralPath $installed) {
            $stamp = Get-Date -Format "yyyyMMdd-HHmmssfff"
            New-Item -ItemType Directory -Path $BackupRoot -Force | Out-Null
            $backup = Join-Path $BackupRoot "$SkillName-$stamp"
            $i = 1
            while (Test-Path -LiteralPath $backup) {
                $backup = Join-Path $BackupRoot "$SkillName-$stamp-$i"
                $i += 1
            }
            Write-Step "backup $installed -> $backup"
            Move-Item -LiteralPath $installed -Destination $backup
        }

        Write-Step "installing $installed"
        Copy-SkillTree $sourceDir $installed
        Remove-Obsolete $installed
        if ($backup) {
            $oldAuto = Join-Path $backup "references\lessons\auto"
            if (Test-Path -LiteralPath $oldAuto) {
                $mergeScript = Join-Path $installed "scripts\merge_auto_lessons.py"
                if (Test-Path -LiteralPath $mergeScript) {
                    Invoke-Python -ArgList @($mergeScript, $oldAuto,
                        (Join-Path $installed "references\lessons\auto"))
                    if ($LASTEXITCODE -eq 0) {
                        Write-Step "auto lessons preserved from previous install"
                    } else {
                        Write-Step "auto lessons merge failed (backup kept at $backup)"
                    }
                } else {
                    Write-Step "auto lessons merge skipped: helper missing (backup kept at $backup)"
                }
            }
        }

        if (-not $NoRequests) {
            if (Test-Requests) {
                Write-Step "requests: installed"
            } else {
                $doInstall = $false
                if ($Yes) {
                    $doInstall = $true
                } elseif ([Environment]::UserInteractive) {
                    $answer = Read-Host "requests is missing. Install it with pip --user? (y/N)"
                    $doInstall = ($answer -match '^(?i:y|yes)$')
                }
                if ($doInstall) {
                    Write-Step "installing requests (pip --user)"
                    & $script:PyExe @script:PyPrefix -m pip install --user requests
                } else {
                    Write-Step "requests missing (optional): python -m pip install --user requests"
                }
            }
        }

        Write-Step "running doctor"
        Invoke-Python -ArgList @((Join-Path $installed "scripts\ctf.py"), "doctor")
        if ($LASTEXITCODE -ne 0) {
            Write-Step "doctor exit $LASTEXITCODE (review the checks above)"
        }

        if ($ReferenceSource) {
            Write-Step "importing private reference"
            Invoke-Python -ArgList @((Join-Path $installed "scripts\ctf.py"),
                "library", "import", "--source", $ReferenceSource)
            if ($LASTEXITCODE -ne 0) {
                Write-Step "reference import failed (exit $LASTEXITCODE)"
            }
        }
    }

    if ($DryRun) {
        Write-Step "dry run complete; nothing changed"
    } else {
        Write-Step "ready: type sunshine_CTF in your agent"
    }
    exit 0
} catch {
    Write-Host "[FAIL] $($_.Exception.Message)" -ForegroundColor Red
    exit 1
} finally {
    foreach ($dir in $script:TempDirs) {
        Remove-Item -LiteralPath $dir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
