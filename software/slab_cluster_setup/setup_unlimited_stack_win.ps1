<#
.SYNOPSIS
  SlabBoard V19 — Unlimited Slab Stacking Mesh Setup (Windows 11, 2 bis 64+ Slabs)
.DESCRIPTION
  Konfiguriert 1-Hop Peer-to-Peer USB4NET-Adapter (Port 0 Down <-> Port 1 Up, Tiefe = 1),
  aktiviert IP-Forwarding, Jumbo-MTU (65520/9014), RSS & TCP-Tuning und legt statische
  Multi-Hop-Routen fuer bis zu 64 Slabs an.
.EXAMPLE
  .\setup_unlimited_stack_win.ps1 -SlabId 1 -TotalSlabs 4
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateRange(1, 64)]
    [int]$SlabId,

    [ValidateRange(2, 64)]
    [int]$TotalSlabs = 4,

    [string]$DownAdapter = "",
    [string]$UpAdapter = ""
)

$ErrorActionPreference = "Stop"
Write-Host "=== SlabBoard V19 Unlimited Stack (Windows 11) — Slab #$SlabId / $TotalSlabs ===" -ForegroundColor Cyan

# 1. USB4 / Thunderbolt P2P Netzwerkadapter erkennen
$usb4 = Get-NetAdapter | Where-Object {
    $_.InterfaceDescription -match "USB4|Thunderbolt" -and $_.Status -ne "Disabled"
} | Sort-Object Name

if (-not $DownAdapter -and $SlabId -gt 1 -and $usb4.Count -ge 1) { $DownAdapter = $usb4[0].Name }
if (-not $UpAdapter -and $SlabId -lt $TotalSlabs) {
    if ($SlabId -eq 1 -and $usb4.Count -ge 1) { $UpAdapter = $usb4[0].Name }
    elseif ($usb4.Count -ge 2) { $UpAdapter = $usb4[1].Name }
}

function Set-Usb4Link {
    param([string]$Name, [int]$Hop, [int]$HostOctet)
    if ([string]::IsNullOrWhiteSpace($Name)) { return }
    $ip = "10.48.$Hop.$HostOctet"
    Write-Host "  Konfiguriere '$Name' -> $ip/30 (Forwarding + RSS + Jumbo)" -ForegroundColor Green
    Remove-NetIPAddress -InterfaceAlias $Name -AddressFamily IPv4 -Confirm:$false -ErrorAction SilentlyContinue
    New-NetIPAddress -InterfaceAlias $Name -IPAddress $ip -PrefixLength 30 | Out-Null
    Set-NetIPInterface -InterfaceAlias $Name -Forwarding Enabled -NlMtuBytes 65520 -ErrorAction SilentlyContinue
    if ((Get-NetIPInterface -InterfaceAlias $Name -AddressFamily IPv4).NlMtu -lt 9000) {
        Set-NetIPInterface -InterfaceAlias $Name -NlMtuBytes 9000 -ErrorAction SilentlyContinue
    }
    Enable-NetAdapterRss -Name $Name -ErrorAction SilentlyContinue
}

if ($SlabId -gt 1) { Set-Usb4Link -Name $DownAdapter -Hop ($SlabId - 1) -HostOctet 2 }
if ($SlabId -lt $TotalSlabs) { Set-Usb4Link -Name $UpAdapter -Hop $SlabId -HostOctet 1 }

# 2. Global TCP-Optimierung fuer 40G USB4NET (< 0,25 ms/Hop)
netsh int tcp set global autotuninglevel=normal | Out-Null
netsh int tcp set global rss=enabled | Out-Null
netsh int tcp set supplemental template=Internet congestionprovider=ctcp | Out-Null

# 3. Multi-Hop-Routen fuer alle anderen Hops im Stack setzen (1..TotalSlabs-1)
for ($h = 1; $h -lt $TotalSlabs; $h++) {
    $dest = "10.48.$h.0/30"
    if ($h -lt ($SlabId - 1) -and $DownAdapter) {
        $gw = "10.48.$($SlabId - 1).1"
        New-NetRoute -DestinationPrefix $dest -InterfaceAlias $DownAdapter -NextHop $gw -ErrorAction SilentlyContinue | Out-Null
    } elseif ($h -gt $SlabId -and $UpAdapter) {
        $gw = "10.48.$SlabId.2"
        New-NetRoute -DestinationPrefix $dest -InterfaceAlias $UpAdapter -NextHop $gw -ErrorAction SilentlyContinue | Out-Null
    }
}

Write-Host "Fertig! Latenz-Test: ping 10.48.$SlabId.2 (Ziel: < 0,25 ms pro Hop)" -ForegroundColor Cyan
