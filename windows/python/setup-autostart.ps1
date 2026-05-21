#requires -version 5.0
# Auto-start the tray on user login by creating a shortcut in shell:startup.
#
# Usage:
#   .\setup-autostart.ps1            # show what would happen (dry run)
#   .\setup-autostart.ps1 -Enable    # actually install the shortcut
#   .\setup-autostart.ps1 -Disable   # remove it
#
# STUB GUARD: by default this script only reports its plan. Pass -Enable
# (or -Disable) to actually act. Per the design, auto-start logic is
# present and functional but opted-into deliberately.

param(
  [switch]$Enable,
  [switch]$Disable
)

$ErrorActionPreference = 'Stop'

$here       = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPy     = Join-Path $here '.venv\Scripts\pythonw.exe'
$sysPyw     = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
$python     = if (Test-Path $venvPy) { $venvPy } elseif ($sysPyw) { $sysPyw } else { $null }
$startupDir = [Environment]::GetFolderPath('Startup')
$lnkPath    = Join-Path $startupDir 'github-poll-sync.lnk'

if ($Disable) {
  if (Test-Path $lnkPath) {
    Remove-Item $lnkPath
    Write-Host "removed $lnkPath"
  } else {
    Write-Host "no shortcut at $lnkPath, nothing to do"
  }
  exit 0
}

if (-not $python) {
  Write-Error "pythonw.exe not found (checked $venvPy and PATH). Install Python or create a venv in $here\.venv."
  exit 1
}

Write-Host "would create startup shortcut:"
Write-Host "  target:    $python"
Write-Host "  arguments: -m poll_sync.tray"
Write-Host "  workdir:   $here"
Write-Host "  location:  $lnkPath"

if (-not $Enable) {
  Write-Host ""
  Write-Host "dry run. re-run with -Enable to install, -Disable to remove."
  exit 0
}

$wsh = New-Object -ComObject WScript.Shell
$lnk = $wsh.CreateShortcut($lnkPath)
$lnk.TargetPath       = $python
$lnk.Arguments        = '-m poll_sync.tray'
$lnk.WorkingDirectory = $here
$lnk.WindowStyle      = 7   # minimized; pythonw is windowless anyway
$lnk.Save()
Write-Host "installed $lnkPath"
