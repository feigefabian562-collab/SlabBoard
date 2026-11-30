<#
.SYNOPSIS
  SlabBoard V19 — 2-Slab Gaming-Offload Launcher (Slab #1 Spiel + Slab #2 Server/Stream/Overlay)
.DESCRIPTION
  Prueft den 40G-USB4NET-Link zu Slab #2 (< 0,25 ms RTT), priorisiert den Spielprozess auf Slab #1
  (High Priority) und startet optional Dedicated-Server-Check / OBS-NDI-Stream auf Slab #2.
.EXAMPLE
  .\launch_dual_slab_gaming_offload.ps1 -Slab2Ip "10.48.1.2" -GameExe "C:\Games\Cyberpunk2077\bin\x64\Cyberpunk2077.exe"
#>
[CmdletBinding()]
param(
    [string]$Slab2Ip = "10.48.1.2",
    [Parameter(Mandatory = $true)]
    [string]$GameExe,
    [string]$GameArgs = "",
    [int]$DedicatedServerPort = 25565
)

$ErrorActionPreference = "Stop"
Write-Host "=== SlabBoard V19 Dual-Slab Gaming-Offload ===" -ForegroundColor Cyan

# 1. 40G USB4NET Link-Latenz zu Slab #2 messen
$ping = Test-Connection -ComputerName $Slab2Ip -Count 4 -ErrorAction SilentlyContinue
if ($ping) {
    $avgMs = ($ping | Measure-Object -Property Latency -Average).Average
    Write-Host ("[OK] Link zu Slab #2 ({0}) aktiv — mittlere RTT: {1:N2} ms" -f $Slab2Ip, $avgMs) -ForegroundColor Green
    if ($avgMs -gt 1.0) {
        Write-Warning "RTT > 1 ms! Pruefe, ob Verkehr ueber USB4NET (10.48.x.x) statt WLAN/1GbE laeuft."
    }
} else {
    Write-Warning "Slab #2 ($Slab2Ip) nicht erreichbar. Starte trotzdem lokal auf Slab #1."
}

# 2. Dedicated Server auf Slab #2 pruefen
$srv = Test-NetConnection -ComputerName $Slab2Ip -Port $DedicatedServerPort -WarningAction SilentlyContinue
if ($srv.TcpTestSucceeded) {
    Write-Host "[OK] Dedicated Game-Server auf ${Slab2Ip}:${DedicatedServerPort} bereit!" -ForegroundColor Green
} else {
    Write-Host "[INFO] Kein Server auf ${Slab2Ip}:${DedicatedServerPort} aktiv (optional)." -ForegroundColor DarkGray
}

# 3. Spiel auf Slab #1 mit hoher Prozess-Prioritaet starten
if (-not (Test-Path $GameExe)) {
    throw "Spiel-EXE nicht gefunden: $GameExe"
}
Write-Host "Starte Spiel auf Slab #1 (High Priority)..." -ForegroundColor Cyan
$proc = Start-Process -FilePath $GameExe -ArgumentList $GameArgs -PassThru
Start-Sleep -Seconds 2
try {
    $proc.PriorityClass = [System.Diagnostics.ProcessPriorityClass]::High
    Write-Host "[OK] Prozess '$($proc.ProcessName)' (PID $($proc.Id)) auf High Priority gesetzt." -ForegroundColor Green
} catch {
    Write-Warning "Prioritaet konnte nicht erhoeht werden (Anti-Cheat oder fehlende Admin-Rechte)."
}
Write-Host "Tipp: OBS/NDI-Empfang, Discord & Browser auf Slab #2 ($Slab2Ip) laufen lassen -> 0% Overhead auf Slab #1!" -ForegroundColor Yellow
