$ErrorActionPreference = "Stop"
function Assert($cond, $msg) { if (-not $cond) { throw $msg } }

$root = Split-Path -Parent $PSScriptRoot
$tmp = Join-Path $env:TEMP ("ctf-install-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $tmp | Out-Null

try {
    $env:CTF_BACKUP_DIR = Join-Path $tmp "backups"
    $env:SUNSHINE_SECURITY_HOME = Join-Path $tmp "home"
    $src = Join-Path $tmp "src"
    Copy-Item -Recurse $root $src
    $srcTarget = Join-Path $src "rust\sunshine-tool\target"
    if (Test-Path -LiteralPath $srcTarget) {
        Remove-Item -LiteralPath $srcTarget -Recurse -Force
    }
    New-Item -ItemType Directory -Path $srcTarget -Force | Out-Null
    Set-Content -Path (Join-Path $srcTarget "junk.bin") -Value "junk"
    $dest = Join-Path $tmp "skills"
    & powershell -ExecutionPolicy Bypass -File "$src\install.ps1" `
        -Source $src -Dest $dest -NoRequests -Yes
    Assert ($LASTEXITCODE -eq 0) "installer exit $LASTEXITCODE"
    $installed = Join-Path $dest "sunshine-security"
    Assert (Test-Path "$installed\SKILL.md") "SKILL.md not installed"
    Assert (Test-Path "$installed\scripts\ctf.py") "ctf.py not installed"
    Assert (Test-Path "$installed\rust\sunshine-tool\Cargo.toml") "rust helper not installed"
    Assert (Test-Path "$installed\templates\rust-solver\Cargo.toml") "rust template not installed"
    Assert (-not (Test-Path "$installed\rust\sunshine-tool\target")) "rust target should not be installed"
    Assert (-not (Test-Path "$installed\tests")) "tests should not be installed"

    # obsolete file injection -> upgrade must remove it
    Set-Content -Path "$installed\scripts\fetch_ctf.py" -Value "old"
    & powershell -ExecutionPolicy Bypass -File "$src\install.ps1" `
        -Source $src -Dest $dest -NoRequests -Yes
    Assert ($LASTEXITCODE -eq 0) "upgrade exit $LASTEXITCODE"
    Assert (-not (Test-Path "$installed\scripts\fetch_ctf.py")) "obsolete not removed"
    $backups = Join-Path $tmp "backups"
    Assert (Test-Path $backups) "no backup dir"
    Assert ((Get-ChildItem $backups -Directory -Filter "sunshine-security-*").Count -ge 1) "no backup"

    # optional private reference import (docs only)
    $ref = Join-Path $tmp "ref"
    New-Item -ItemType Directory -Path (Join-Path $ref "alpha\scripts") -Force | Out-Null
    Set-Content -Path (Join-Path $ref "alpha\SKILL.md") -Value "---`nname: alpha`ndescription: test ref`n---"
    Set-Content -Path (Join-Path $ref "alpha\notes.md") -Value "notes"
    Set-Content -Path (Join-Path $ref "alpha\scripts\run.py") -Value "print('x')"
    Set-Content -Path (Join-Path $ref "jaillbrak.md") -Value "jailbreak"
    $refDest = Join-Path $tmp "refskills"
    & powershell -ExecutionPolicy Bypass -File "$src\install.ps1" `
        -Source $src -Dest $refDest -ReferenceSource $ref -NoRequests -Yes
    Assert ($LASTEXITCODE -eq 0) "reference install exit $LASTEXITCODE"
    $private = Join-Path $env:SUNSHINE_SECURITY_HOME "library\hex"
    Assert (Test-Path "$private\alpha\SKILL.md") "reference docs not imported"
    Assert (-not (Test-Path "$private\alpha\scripts")) "reference scripts imported"
    Assert (-not (Test-Path "$private\jaillbrak.md")) "jailbreak imported"

    # legacy ctf-skill-by-sunshine requires explicit consent
    $legacyDest = Join-Path $tmp "legacy"
    New-Item -ItemType Directory -Path (Join-Path $legacyDest "ctf-skill-by-sunshine") -Force | Out-Null
    Set-Content -Path (Join-Path $legacyDest "ctf-skill-by-sunshine\SKILL.md") -Value "old"
    & powershell -ExecutionPolicy Bypass -File "$src\install.ps1" `
        -Source $src -Dest $legacyDest -NoRequests -Yes *> $null
    Assert ($LASTEXITCODE -ne 0) "legacy duplicate trigger was accepted"
    Assert (Test-Path "$legacyDest\ctf-skill-by-sunshine\SKILL.md") "legacy skill was deleted"
    & powershell -ExecutionPolicy Bypass -File "$src\install.ps1" `
        -Source $src -Dest $legacyDest -NoRequests -Yes -KeepLegacy *> $null
    Assert ($LASTEXITCODE -eq 0) "legacy keep consent failed"
    Assert (Test-Path "$legacyDest\ctf-skill-by-sunshine\SKILL.md") "legacy skill was deleted"

    # dry run creates nothing
    $dry = Join-Path $tmp "dry"
    & powershell -ExecutionPolicy Bypass -File "$src\install.ps1" `
        -Source $src -Dest $dry -NoRequests -Yes -DryRun
    Assert ($LASTEXITCODE -eq 0) "dry run exit $LASTEXITCODE"
    Assert (-not (Test-Path $dry)) "dry run created files"

    # an old source without scripts/ctf.py must be rejected
    $old = Join-Path $tmp "old"
    New-Item -ItemType Directory -Path (Join-Path $old "scripts") | Out-Null
    Set-Content -Path (Join-Path $old "SKILL.md") -Value "old"
    $badDest = Join-Path $tmp "bad"
    & powershell -ExecutionPolicy Bypass -File "$src\install.ps1" `
        -Source $old -Dest $badDest -NoRequests -Yes
    Assert ($LASTEXITCODE -ne 0) "old source was accepted"
    Assert (-not (Test-Path $badDest)) "old source wrote files"

    # a source with the wrong version must be rejected
    $oldver = Join-Path $tmp "oldver"
    New-Item -ItemType Directory -Path (Join-Path $oldver "scripts") | Out-Null
    Set-Content -Path (Join-Path $oldver "SKILL.md") -Value 'version: "1.0"'
    Set-Content -Path (Join-Path $oldver "scripts\ctf.py") -Value 'VERSION = "2.9"'
    $badVerDest = Join-Path $tmp "badver"
    & powershell -ExecutionPolicy Bypass -File "$src\install.ps1" `
        -Source $oldver -Dest $badVerDest -NoRequests -Yes
    Assert ($LASTEXITCODE -ne 0) "wrong-version source was accepted"
    Assert (-not (Test-Path $badVerDest)) "wrong-version source wrote files"

    # broken python/python3 shims must fall back to py
    $shim = Join-Path $tmp "shim"
    New-Item -ItemType Directory -Path $shim | Out-Null
    Set-Content -Path (Join-Path $shim "python.bat") -Value "@exit /b 9009"
    Set-Content -Path (Join-Path $shim "python3.bat") -Value "@exit /b 9009"
    $oldPath = $env:PATH
    $env:PATH = "$shim;$oldPath"
    $fallbackDest = Join-Path $tmp "fallback"
    & powershell -ExecutionPolicy Bypass -File "$src\install.ps1" `
        -Source $src -Dest $fallbackDest -NoRequests -Yes
    $fallbackExit = $LASTEXITCODE
    $env:PATH = $oldPath
    Assert ($fallbackExit -eq 0) "python shim fallback failed (exit $fallbackExit)"
    Assert (Test-Path "$fallbackDest\sunshine-security\scripts\ctf.py") `
        "python shim fallback installed nothing"

    Write-Host "PASS install.ps1"
} finally {
    Remove-Item Env:CTF_BACKUP_DIR -ErrorAction SilentlyContinue
    Remove-Item Env:SUNSHINE_SECURITY_HOME -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}
