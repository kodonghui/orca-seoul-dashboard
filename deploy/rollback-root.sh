#!/bin/sh
# Stops only this dashboard and removes only its two service units and firewall file.
# The DB stays in place; root-owned code and configuration move to a backup.
set -eu
PATH=/usr/sbin:/usr/bin:/sbin:/bin; export PATH
cd /
[ "$(id -u)" -eq 0 ] || { echo 'root required' >&2; exit 1; }
[ "$0" = /root/seoul-dashboard-release/rollback-root.sh ] && [ "$(stat -c '%u:%a' "$0")" = '0:700' ] && [ "$(stat -c '%u:%a' /root/seoul-dashboard-release)" = '0:700' ] || { echo 'Use the verified root-owned copy described in deployment-plan.md' >&2; exit 1; }
systemctl disable --now seoul-dashboard.service 2>/dev/null || true
systemctl disable --now seoul-dashboard-firewall.service 2>/dev/null || true
if /usr/sbin/nft list table inet seoul_dashboard >/dev/null 2>&1; then
  /usr/sbin/nft delete table inet seoul_dashboard
fi
rm -f /etc/systemd/system/seoul-dashboard.service /etc/systemd/system/seoul-dashboard-firewall.service /etc/seoul-dashboard.nft /etc/seoul-dashboard-canary
systemctl daemon-reload

# Preserve only this service's root-owned installation, allowing a clean reinstall.
if [ -e /opt/seoul-dashboard ] || [ -e /etc/seoul-dashboard ]; then
  install -d -o root -g root -m 700 /var/lib/seoul-dashboard-backups
  backup=$(mktemp -d /var/lib/seoul-dashboard-backups/rollback.XXXXXX)
  if [ -e /opt/seoul-dashboard ]; then mv -- /opt/seoul-dashboard "$backup/code"; fi
  if [ -e /etc/seoul-dashboard ]; then mv -- /etc/seoul-dashboard "$backup/config"; fi
  echo "Preserved installation: $backup"
fi
