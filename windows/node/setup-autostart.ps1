#requires -version 5.0
# Auto-start the Node tray on user login by creating a shortcut in shell:startup.
#
# Usage:
#   .\setup-autostart.ps1            # dry run
#   .\setup-autostart.ps1 -Enable    # install
#   .\setup-autostart.ps1 -Disable   # remove
#
# STUB GUARD: by default this script only reports its plan. Pass -Enable
# (or -Disable) to actually act.

param(
  [switch]$Enable,
  [switch]$Disable
)

$ErrorActionPreference = 'Stop'

$here       = Split-Path -Parent $MyInvocation.MyCommand.Path
$node       = (Get-Command node.exe -ErrorAction SilentlyContinue).Source
$entry      = Join-Path $here 'src\tray.js'
$startupDir = [Environment]::GetFolderPath('Startup')
$lnkPath    = Join-Path $startupDir 'github-poll-sync-node.lnk'

if ($Disable) {
  if (Test-Path $lnkPath) {
    Remove-Item $lnkPath
    Write-Host "removed $lnkPath"
  } else {
    Write-Host "no shortcut at $lnkPath, nothing to do"
  }
  exit 0
}

if (-not $node) {
  Write-Error "node.exe not found in PATH. Install Node.js first."
  exit 1
}

Write-Host "would create startup shortcut:"
Write-Host "  target:    $node"
Write-Host "  arguments: `"$entry`""
Write-Host "  workdir:   $here"
Write-Host "  location:  $lnkPath"

if (-not $Enable) {
  Write-Host ""
  Write-Host "dry run. re-run with -Enable to install, -Disable to remove."
  exit 0
}

$wsh = New-Object -ComObject WScript.Shell
$lnk = $wsh.CreateShortcut($lnkPath)
$lnk.TargetPath       = $node
$lnk.Arguments        = "`"$entry`""
$lnk.WorkingDirectory = $here
$lnk.WindowStyle      = 7
$lnk.Save()
Write-Host "installed $lnkPath"
