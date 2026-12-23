# Boss testi: her boss ayrı, ekransız süreçte ve kendi kayıt profilinde çalışır; oyuncunun kaydına dokunmaz.
#   tests/bosses.ps1                      12 boss, temel değerle karşılaştırır
#   tests/bosses.ps1 -Zones aquarius      tek boss
#   tests/bosses.ps1 -Save                sonucu temel değer olarak yazar (tests/bosses_temel.json)
[CmdletBinding()]
param(
    [string[]]$Zones = @("aries","taurus","gemini","cancer","leo","virgo","libra","scorpio","sagittarius","capricorn","aquarius","pisces","void"),   # Adım 20: gizli boss Adsız da tam takımda
    [int]$Parallel = 3,
    [double]$MinRamGB = 3.0,
    [int]$TimeoutSec = 420,
    [switch]$Save,
    [string]$Godot = $env:GODOT_BIN
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$root = Split-Path -Parent $PSScriptRoot
if (-not $Godot) { $Godot = Join-Path $env:USERPROFILE "Downloads/Godot_v4.7.2-stable_win64.exe/Godot_v4.7.2-stable_win64_console.exe" }
if (-not (Test-Path -LiteralPath $Godot)) { throw "Godot bulunamadı. GODOT_BIN değişkenini veya -Godot parametresini kullanın." }
$Zones = @($Zones | ForEach-Object { $_ -split "," })
$out = Join-Path $root ".godot/verification/bosses"
New-Item -ItemType Directory -Force -Path $out | Out-Null
$basePath = Join-Path $PSScriptRoot "bosses_temel.json"
function Get-FreeRam { (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB }
$queue = New-Object System.Collections.Queue
foreach ($z in $Zones) { $queue.Enqueue($z) }
$run = @{}; $late = @(); $peak = 0
$old = $env:APPDATA, $env:LOCALAPPDATA, $env:BOSS_OUT
try {
    while ($queue.Count -gt 0 -or $run.Count -gt 0) {
        while ($queue.Count -gt 0 -and $run.Count -lt $Parallel -and (Get-FreeRam) -ge $MinRamGB) {
            $z = $queue.Dequeue()
            $prof = Join-Path $out "profil-$z"
            New-Item -ItemType Directory -Force -Path $prof | Out-Null
            $json = Join-Path $out "$z.json"
            if (Test-Path -LiteralPath $json) { Remove-Item -LiteralPath $json -Confirm:$false }
            $env:APPDATA = $prof; $env:LOCALAPPDATA = $prof; $env:BOSS_OUT = $out
            $p = Start-Process -FilePath $Godot -PassThru -WindowStyle Hidden -WorkingDirectory $root `
                -ArgumentList "--headless --fixed-fps 60 --path . res://tests/bosses.tscn -- $z" `
                -RedirectStandardOutput (Join-Path $out "$z.log") -RedirectStandardError (Join-Path $out "$z.err")
            $null = $p.Handle
            try { $p.PriorityClass = "BelowNormal" } catch {}
            $run[$z] = @{ P = $p; T = Get-Date }
        }
        Start-Sleep -Milliseconds 700
        if ($run.Count -gt $peak) { $peak = $run.Count }
        foreach ($z in @($run.Keys)) {
            $r = $run[$z]
            if ($r.P.HasExited) { $run.Remove($z); Write-Host "bitti $z" }
            elseif (((Get-Date) - $r.T).TotalSeconds -gt $TimeoutSec) {
                & taskkill.exe /PID $r.P.Id /T /F | Out-Null   # yalnız bu testin kendi süreci
                $late += $z; $run.Remove($z); Write-Host "sure asimi $z"
            }
        }
    }
} finally {
    $env:APPDATA, $env:LOCALAPPDATA, $env:BOSS_OUT = $old
    foreach ($r in $run.Values) { if (-not $r.P.HasExited) { & taskkill.exe /PID $r.P.Id /T /F | Out-Null } }
}
$base = $null
if (Test-Path -LiteralPath $basePath) { $base = Get-Content -LiteralPath $basePath -Raw -Encoding UTF8 | ConvertFrom-Json }
$all = [ordered]@{}; $bad = 0
foreach ($z in $Zones) {
    $err = @(Get-Content -LiteralPath (Join-Path $out "$z.err"), (Join-Path $out "$z.log") -Encoding UTF8 | Where-Object { $_ -match '^\s*(SCRIPT ERROR|ERROR|USER ERROR):' -and $_ -notmatch 'resources still in use|ObjectDB instances' } | Group-Object | ForEach-Object { "$($_.Count)x $($_.Name)" })
    $jp = Join-Path $out "$z.json"
    if (-not (Test-Path -LiteralPath $jp)) { Write-Host "HATA $z : sonuç yok $(if ($late -contains $z) {'(süre aşımı)'})  $err"; $bad++; continue }
    $j = Get-Content -LiteralPath $jp -Raw -Encoding UTF8 | ConvertFrom-Json
    $j | Add-Member -NotePropertyName errors -NotePropertyValue $err -Force
    $all[$z] = $j
    $diff = @()
    if ($base -and $base.$z -and -not $Save) {
        $b = $base.$z
        foreach ($k in "max_hp","dmg_mult","radius") { if ([math]::Abs($j.$k - $b.$k) -gt 0.001) { $diff += "$k $($b.$k) -> $($j.$k)" } }
        foreach ($k in "on","arka") { if ([math]::Abs($j.hit.$k - $b.hit.$k) -gt 0.01) { $diff += "hasar orani $k $($b.hit.$k) -> $($j.hit.$k)" } }
        if ($j.low_min -lt $b.low_min - 0.03) { $diff += "zemine girme $($b.low_min) -> $($j.low_min)" }
        foreach ($a in $b.attacks.PSObject.Properties) { foreach ($e in $a.Value.PSObject.Properties) {
            $n = $j.attacks.($a.Name).($e.Name)
            if (-not $n) { $diff += "eksik saldırı $($a.Name) evre $($e.Name)"; continue }
            foreach ($k in "windup","act","recover") { if ([math]::Abs($n.$k - $e.Value.$k) -gt 0.06) { $diff += "$($a.Name)/$($e.Name) $k $($e.Value.$k) -> $($n.$k)" } }
        } }
        foreach ($e in $err) { $t = $e -replace '^\d+x ',''; if (-not (@($b.errors) -match [regex]::Escape($t))) { $diff += "yeni hata: $t" } }
    }
    $known = if ($base -and $base.$z) { @($base.$z.fails) } else { @() }
    $new = @($j.fails | Where-Object { $known -notcontains $_ })
    $ok = ($new.Count -eq 0 -and $diff.Count -eq 0 -and ($base -or $err.Count -eq 0))
    if (-not $ok) { $bad++ }
    Write-Host ("{0} {1,-12} saldırı {2} evre {3} en alt {4} m tepe {5} m hata satırı {6} {7}" -f $(if ($ok) {"TAMAM"} else {"BAK  "}), $z, @($j.attacks.PSObject.Properties).Count, ($j.phases -join ","), $j.low_min, $j.top, $err.Count, ((@($j.fails) + @($j.notes) + $diff + $err) -join " | "))
}
if ($Save) { [System.IO.File]::WriteAllText($basePath, ($all | ConvertTo-Json -Depth 8), (New-Object System.Text.UTF8Encoding($false))); Write-Host "temel değer yazıldı: $basePath" }
Write-Host "BOSSES $($Zones.Count - $bad)/$($Zones.Count) en çok $peak aynı anda"
exit $(if ($bad) { 1 } else { 0 })
