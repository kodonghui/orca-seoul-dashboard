#!/bin/sh
# Stops only this dashboard and removes only its two service units and firewall file.
# The dashboard DB and code are retained for recovery.
set -eu
[ "$(id -u)" -eq 0 ] || { echo 'root required' >&2; exit 1; }
systemctl disable --now seoul-dashboard.service 2>/dev/null || true
systemctl disable --now seoul-dashboard-firewall.service 2>/dev/null || true
if /usr/sbin/nft list table inet seoul_dashboard >/dev/null 2>&1; then
  /usr/sbin/nft delete table inet seoul_dashboard
fi
rm -f /etc/systemd/system/seoul-dashboard.service /etc/systemd/system/seoul-dashboard-firewall.service /etc/seoul-dashboard.nft /etc/seoul-dashboard-canary
systemctl daemon-reload
