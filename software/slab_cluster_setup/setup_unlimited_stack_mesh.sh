#!/usr/bin/env bash
# SlabBoard V19 — Unlimited Slab Stacking Mesh Setup (Linux, 2 bis 64+ Slabs)
# Nutzt 1-Hop Peer-to-Peer USB4NET (Port 1 Up <-> Port 0 Down, Tiefe = 1 -> KEIN 6-Hop-USB4-Limit!)
# + Layer-3 OSPF Routing (FRR) + MTU 65520 (Jumbo Frames) + TCP BBR + RSS/RPS.
#
# Aufruf auf jedem Slab:
#   sudo ./setup_unlimited_stack_mesh.sh <SLAB_ID 1..64> [DOWN_IF] [UP_IF]
# Beispiel Slab #1: sudo ./setup_unlimited_stack_mesh.sh 1
# Beispiel Slab #2: sudo ./setup_unlimited_stack_mesh.sh 2 thunderbolt0 thunderbolt1
set -euo pipefail

SLAB_ID="${1:-}"
if [[ -z "${SLAB_ID}" || ! "${SLAB_ID}" =~ ^[0-9]+$ || "${SLAB_ID}" -lt 1 || "${SLAB_ID}" -gt 250 ]]; then
  echo "Usage: sudo $0 <SLAB_ID 1..250> [DOWN_IF] [UP_IF]" >&2
  exit 1
fi

# USB4NET / Thunderbolt-Net Interfaces automatisch erkennen, falls nicht uebergeben
mapfile -t TB_IFS < <(ls /sys/class/net 2>/dev/null | grep -E '^(thunderbolt|usb4net)' | sort || true)
DOWN_IF="${2:-${TB_IFS[0]:-}}"
UP_IF="${3:-${TB_IFS[1]:-}}"

echo "=== SlabBoard V19 Unlimited Stack Mesh (Slab #${SLAB_ID}) ==="
echo "  DOWN_IF (zu Slab #$((SLAB_ID - 1))): ${DOWN_IF:-<keines>}"
echo "  UP_IF   (zu Slab #$((SLAB_ID + 1))): ${UP_IF:-<keines>}"

# 1. Kernel-Tuning: IPv4-Forwarding, TCP BBR, 40G-Socket-Buffer
cat <<'EOF' > /etc/sysctl.d/99-slabboard-usb4-mesh.conf
net.ipv4.ip_forward = 1
net.ipv4.conf.all.rp_filter = 0
net.ipv4.conf.default.rp_filter = 0
net.core.default_qdisc = fq
net.ipv4.tcp_congestion_control = bbr
net.core.rmem_max = 134217728
net.core.wmem_max = 134217728
net.ipv4.tcp_rmem = 4096 87380 67108864
net.ipv4.tcp_wmem = 4096 65536 67108864
net.core.netdev_max_backlog = 250000
EOF
sysctl --system >/dev/null

# 2. Loopback-Router-ID (eindeutig im gesamten Stack: 10.255.0.<SLAB_ID>/32)
ip addr replace "10.255.0.${SLAB_ID}/32" dev lo

configure_link() {
  local iface="$1"
  local hop="$2"
  local side="$3" # 1 = unterer Slab (Up-Port), 2 = oberer Slab (Down-Port)
  [[ -z "${iface}" ]] && return 0
  if ! ip link show "${iface}" >/dev/null 2>&1; then
    echo "  WARNUNG: Interface ${iface} nicht gefunden — uebersprungen."
    return 0
  fi
  ip link set dev "${iface}" mtu 65520 up || ip link set dev "${iface}" mtu 9000 up
  ip addr flush dev "${iface}" || true
  ip addr add "10.48.${hop}.${side}/30" dev "${iface}"
  # RPS aktivieren (Pakete auf alle CPU-Kerne verteilen)
  for rps in /sys/class/net/"${iface}"/queues/rx-*/rps_cpus; do
    [[ -w "${rps}" ]] && echo "ffff" > "${rps}" || true
  done
  echo "  OK: ${iface} -> 10.48.${hop}.${side}/30 (MTU $(cat /sys/class/net/"${iface}"/mtu))"
}

# Hop k verbindet Slab k (UP_IF = .1) mit Slab k+1 (DOWN_IF = .2)
if [[ "${SLAB_ID}" -gt 1 && -n "${DOWN_IF}" ]]; then
  configure_link "${DOWN_IF}" "$((SLAB_ID - 1))" 2
fi
if [[ -n "${UP_IF}" ]]; then
  configure_link "${UP_IF}" "${SLAB_ID}" 1
fi

# 3. FRR / OSPF Konfiguration erzeugen (automatisches Multi-Hop-Routing fuer 2..64+ Slabs!)
if command -v vtysh >/dev/null 2>&1 || [[ -d /etc/frr ]]; then
  mkdir -p /etc/frr
  sed -i 's/^ospfd=no/ospfd=yes/' /etc/frr/daemons 2>/dev/null || true
  cat <<EOF > /etc/frr/frr.conf
frr defaults traditional
hostname slab-${SLAB_ID}
!
router ospf
 ospf router-id 10.255.0.${SLAB_ID}
 network 10.255.0.${SLAB_ID}/32 area 0.0.0.0
 network 10.48.0.0/16 area 0.0.0.0
 timers throttle spf 50 100 500
!
line vty
!
EOF
  systemctl enable --now frr 2>/dev/null || systemctl restart frr 2>/dev/null || true
  echo "  FRR/OSPF konfiguriert (Router-ID 10.255.0.${SLAB_ID})."
else
  echo "  HINWEIS: FRR nicht installiert. Fuer >2 Slabs installieren: sudo apt install -y frr"
fi

echo "Fertig! Ping-Test zum Nachbarn: ping -c 3 10.48.${SLAB_ID}.2 (oder 10.255.0.<ziel_id>)"
