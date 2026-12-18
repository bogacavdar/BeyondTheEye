[CmdletBinding()]
param([string]$Godot = $env:GODOT_BIN)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (-not $Godot) {
    $command = Get-Command godot -ErrorAction SilentlyContinue
    if ($command) { $Godot = $command.Source }
}
if (-not $Godot) {
    $Godot = Join-Path $env:USERPROFILE "Downloads/Godot_v4.7.2-stable_win64.exe/Godot_v4.7.2-stable_win64.exe"
}
& (Join-Path $PSScriptRoot "Verify.ps1") -Full -Godot $Godot
$build = Join-Path $root "build/windows"
New-Item -ItemType Directory -Force -Path $build | Out-Null
$log = & $Godot --headless --path $root --export-release Windows (Join-Path $build "BeyondTheEye.exe") 2>&1 | Out-String
$code = $LASTEXITCODE
$log | Set-Content -LiteralPath (Join-Path $build "export.log") -Encoding utf8
if ($code -ne 0 -or $log -match '(?m)(SCRIPT ERROR:|ERROR:)' -or
    -not (Test-Path -LiteralPath (Join-Path $build "BeyondTheEye.exe"))) {
    throw "Windows dışa aktarma başarısız. Günlük $build/export.log"
}
Write-Output "Windows paketi $build"
