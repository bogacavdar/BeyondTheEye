[CmdletBinding()]
param(
    [string]$Scene = "res://scenes/main.tscn",
    [switch]$Full,
    [string]$Godot = $env:GODOT_BIN
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (-not $Godot) {
    $command = Get-Command godot -ErrorAction SilentlyContinue
    if ($command) { $Godot = $command.Source }
}
if (-not $Godot) {
    $candidate = Join-Path $env:USERPROFILE "Downloads/Godot_v4.7.2-stable_win64.exe/Godot_v4.7.2-stable_win64.exe"
    if (Test-Path -LiteralPath $candidate) { $Godot = $candidate }
}
if (-not $Godot -or -not (Test-Path -LiteralPath $Godot)) {
    throw "Godot bulunamadı. GODOT_BIN değişkenini veya -Godot parametresini kullanın."
}
$scenes = if ($Full) {
    @("res://scenes/main.tscn", "res://scenes/hub.tscn", "res://scenes/tutorial.tscn", "res://scenes/room.tscn")
} else { @($Scene) }
foreach ($item in $scenes) {
    if ($item -notmatch '^res://scenes/[a-zA-Z0-9_/-]+\.tscn$' -or
        -not (Test-Path -LiteralPath (Join-Path $root $item.Substring(6)))) {
        throw "Sahne bulunamadı veya yolu geçersiz: $item"
    }
}
$logDir = Join-Path $root ".godot/verification"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$oldAppData = $env:APPDATA
$oldLocalAppData = $env:LOCALAPPDATA
try {
    $env:APPDATA = Join-Path $logDir "profile"
    $env:LOCALAPPDATA = $env:APPDATA
    function Invoke-ProjectCheck([string[]]$Arguments, [string]$Name) {
        $result = & $Godot --headless --path $root @Arguments 2>&1 | Out-String
        $code = $LASTEXITCODE
        $result | Set-Content -LiteralPath (Join-Path $logDir "$Name.log") -Encoding utf8
        if (($Name -ne "import" -and $result -notmatch "SMOKE OK") -or $code -ne 0 -or $result -match '(?m)(SCRIPT ERROR:|ERROR:)') {
            throw "$Name başarısız. Günlük $logDir/$Name.log"
        }
        Write-Output "$Name OK"
    }
    if ($Full -or -not (Test-Path -LiteralPath (Join-Path $root ".godot/global_script_class_cache.cfg"))) {
        Invoke-ProjectCheck @("--editor", "--import") "import"
    }
    foreach ($item in $scenes) {
        $name = [IO.Path]::GetFileNameWithoutExtension($item)
        Invoke-ProjectCheck @("--quit-after", "1200", "res://tests/scene_smoke.tscn", "--", $item) $name
    }
} finally {
    $env:APPDATA = $oldAppData
    $env:LOCALAPPDATA = $oldLocalAppData
}
