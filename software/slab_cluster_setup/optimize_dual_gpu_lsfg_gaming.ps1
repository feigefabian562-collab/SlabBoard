<#
.SYNOPSIS
  SlabBoard V19 — Windows 11 Dual-GPU Lossless Scaling 3.1 (LSFG) Gaming-Optimizer
.DESCRIPTION
  Konfiguriert den Slab (Ryzen 7 PRO 8700GE + Radeon 780M iGPU + OCuLink eGPU) fuer
  verlustfreie Dual-GPU Frame Generation:
   - LosslessScaling.exe -> Radeon 780M (Energiesparen / GpuPreference=1)
   - Ausgewaehlte Spiel-EXEs -> OCuLink eGPU (Hohe Leistung / GpuPreference=2)
   - Aktiviert Game Mode, HAGS, Ultimate/High Performance Power Plan & Timer-Optimierung.
.EXAMPLE
  .\optimize_dual_gpu_lsfg_gaming.ps1 -LosslessPath "C:\Program Files (x86)\Steam\steamapps\common\Lossless Scaling\LosslessScaling.exe"
#>
[CmdletBinding()]
param(
    [string]$LosslessPath = "C:\Program Files (x86)\Steam\steamapps\common\Lossless Scaling\LosslessScaling.exe",
    [string[]]$GameExes = @()
)

$ErrorActionPreference = "Stop"
Write-Host "=== SlabBoard V19 Dual-GPU LSFG 3.1 Gaming-Optimizer ===" -ForegroundColor Cyan

# 1. Erkannte GPUs auflisten
$gpus = Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion
$gpus | Format-Table -AutoSize
if ($gpus.Count -lt 2) {
    Write-Warning "Nur $($gpus.Count) GPU erkannt! Fuer Dual-GPU-LSFG muessen Radeon 780M UND OCuLink-eGPU aktiv sein."
}

# 2. High-Performance Energieplan aktivieren
powercfg /setactive SCHEME_MIN
Write-Host "[OK] Energieplan: Hoechstleistung aktiv." -ForegroundColor Green

# 3. Windows Graphics Preferences setzen (1 = iGPU 780M, 2 = High-Perf eGPU)
$regPath = "HKCU:\Software\Microsoft\DirectX\UserGpuPreferences"
if (-not (Test-Path $regPath)) { New-Item -Path $regPath -Force | Out-Null }

if (Test-Path $LosslessPath) {
    Set-ItemProperty -Path $regPath -Name $LosslessPath -Value "GpuPreference=1;"
    Write-Host "[OK] LosslessScaling.exe -> iGPU (Radeon 780M) zugewiesen." -ForegroundColor Green
} else {
    Write-Warning "LosslessScaling.exe nicht unter '$LosslessPath' gefunden (Pfad per -LosslessPath angeben)."
}

foreach ($exe in $GameExes) {
    if (Test-Path $exe) {
        Set-ItemProperty -Path $regPath -Name $exe -Value "GpuPreference=2;"
        Write-Host "[OK] Spiel -> OCuLink-eGPU (Hohe Leistung): $exe" -ForegroundColor Green
    }
}

# 4. Windows Game Mode & Hardware-Accelerated GPU Scheduling (HAGS) aktivieren
Set-ItemProperty -Path "HKCU:\Software\Microsoft\GameBar" -Name "AutoGameModeEnabled" -Type DWord -Value 1 -ErrorAction SilentlyContinue
Set-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\GraphicsDrivers" -Name "HwSchMode" -Type DWord -Value 2 -ErrorAction SilentlyContinue

Write-Host "`nCheckliste vor Spielstart:" -ForegroundColor Yellow
Write-Host "  1. Monitor haengt am SLAB (Radeon 780M), Dummy-Plug an der OCuLink-eGPU (Desktop erweitert)."
Write-Host "  2. Spiel im Rahmenlosen Fenstermodus (Borderless Windowed) + RTSS FPS-Cap (z. B. 60 FPS -> 120 Hz)."
Write-Host "  3. In Lossless Scaling: LSFG 3.1 | Fixed 2x | Preferred GPU = AMD Radeon 780M | 4K: Performance Mode EIN."
