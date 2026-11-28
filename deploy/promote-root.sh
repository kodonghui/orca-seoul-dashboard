#!/bin/sh
# After the first-device signal and explicit approval, allow all three approved devices.
set -eu
PATH=/usr/sbin:/usr/bin:/sbin:/bin; export PATH
cd /
[ "$(id -u)" -eq 0 ] || { echo 'root required' >&2; exit 1; }
[ "$0" = /root/seoul-dashboard-release/promote-root.sh ] && [ "$(stat -c '%u:%a' "$0")" = '0:700' ] && [ "$(stat -c '%u:%a' /root/seoul-dashboard-release)" = '0:700' ] || { echo 'Use the verified root-owned copy described in deployment-plan.md' >&2; exit 1; }
[ "$#" -eq 3 ] || { echo 'Supply iphone-15-pro, elddlwkd, saltulux-desktop IPv4 addresses in that order.' >&2; exit 1; }
[ -f /etc/seoul-dashboard-canary ] && [ -f /etc/seoul-dashboard.nft ] || { echo 'No first-device deployment found' >&2; exit 1; }
/usr/bin/python3 -I - "$@" <<'PY'
import ipaddress,json,subprocess,sys
from pathlib import Path
ips=[ipaddress.IPv4Address(x) for x in sys.argv[1:]]
if len(set(ips))!=3 or any(ip not in ipaddress.IPv4Network('100.64.0.0/10') for ip in ips):
    raise SystemExit('Expected three distinct Tailscale IPv4 addresses')
if Path('/etc/seoul-dashboard-canary').read_text().splitlines()!=list(map(str,ips)):
    raise SystemExit('Addresses differ from the first-device installation')
status=json.loads(subprocess.run(['/usr/bin/tailscale','status','--json'],capture_output=True,text=True,check=True,timeout=15).stdout)
by_name={p.get('DNSName','').split('.')[0]:p.get('TailscaleIPs',[]) for p in status.get('Peer',{}).values()}
if any(str(ip) not in by_name.get(name,[]) for name,ip in zip(('iphone-15-pro','elddlwkd','saltulux-desktop'),ips)):
    raise SystemExit('Addresses do not match the three approved devices')
PY
systemctl is-active --quiet seoul-dashboard-firewall.service
/usr/sbin/nft list table inet seoul_dashboard >/dev/null
new_config= transaction= restore=
cleanup() { for file in "$new_config" "$transaction" "$restore"; do [ -z "$file" ] || rm -f -- "$file"; done; }
trap cleanup EXIT
new_config=$(mktemp /etc/.seoul-dashboard-new.XXXXXX)
transaction=$(mktemp /run/seoul-dashboard-promote.XXXXXX)
restore=$(mktemp /run/seoul-dashboard-restore.XXXXXX)
cat > "$new_config" <<NFT
table inet seoul_dashboard {
 chain protect_dashboard {
  type filter hook input priority -5; policy accept;
  tcp dport 8790 iifname "lo" accept
  tcp dport 8790 iifname "tailscale0" ip saddr { $1, $2, $3 } accept
  tcp dport 8790 counter drop
 }
}
NFT
cat > "$transaction" <<NFT
flush chain inet seoul_dashboard protect_dashboard
add rule inet seoul_dashboard protect_dashboard tcp dport 8790 iifname "lo" accept
add rule inet seoul_dashboard protect_dashboard tcp dport 8790 iifname "tailscale0" ip saddr { $1, $2, $3 } accept
add rule inet seoul_dashboard protect_dashboard tcp dport 8790 counter drop
NFT
cat > "$restore" <<NFT
flush chain inet seoul_dashboard protect_dashboard
add rule inet seoul_dashboard protect_dashboard tcp dport 8790 iifname "lo" accept
add rule inet seoul_dashboard protect_dashboard tcp dport 8790 iifname "tailscale0" ip saddr { $1 } accept
add rule inet seoul_dashboard protect_dashboard tcp dport 8790 counter drop
NFT
chmod 644 "$new_config"
/usr/sbin/nft -c -f "$transaction"
/usr/sbin/nft -f "$transaction"
if ! mv -f -- "$new_config" /etc/seoul-dashboard.nft; then
  if ! /usr/sbin/nft -f "$restore"; then
    systemctl stop seoul-dashboard.service || true
    echo 'Failed to restore first-device firewall; dashboard stop was attempted; verify immediately' >&2
  fi
  exit 1
fi
rm -f /etc/seoul-dashboard-canary
