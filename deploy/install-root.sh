#!/bin/sh
# Run only after release approval and after QA creates deploy/RELEASE_READY.
set -eu
[ "$(id -u)" -eq 0 ] || { echo 'root required' >&2; exit 1; }
[ "$#" -eq 3 ] || { echo 'Supply the verified IPv4 addresses of iphone-15-pro, elddlwkd, saltulux-desktop in that order.' >&2; exit 1; }
source_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
[ -f "$source_dir/deploy/RELEASE_READY" ] || { echo 'Release gate is not passed; installation refused.' >&2; exit 1; }
/usr/bin/python3 - "$@" <<'PY'
import ipaddress,sys
ips=[ipaddress.IPv4Address(x) for x in sys.argv[1:]]
if len(set(ips)) != 3 or any(ip not in ipaddress.IPv4Network('100.64.0.0/10') for ip in ips):
    raise SystemExit('Expected three distinct Tailscale IPv4 addresses')
PY
for item in /etc/seoul-dashboard.nft /etc/systemd/system/seoul-dashboard.service /etc/systemd/system/seoul-dashboard-firewall.service /home/orca/.local/opt/seoul-dashboard; do
  [ ! -e "$item" ] || { echo "Already exists: $item; refusing to overwrite" >&2; exit 1; }
done
[ -d /home/orca ] || { echo 'Missing /home/orca' >&2; exit 1; }
install -d -o orca -g orca -m 700 /home/orca/.local/opt/seoul-dashboard /home/orca/.local/state/seoul-dashboard /home/orca/.config/seoul-dashboard
for item in dashboard db config web; do cp -a "$source_dir/$item" /home/orca/.local/opt/seoul-dashboard/; done
chown -R orca:orca /home/orca/.local/opt/seoul-dashboard
install -m 644 "$source_dir/deploy/seoul-dashboard.service" /etc/systemd/system/seoul-dashboard.service
install -m 644 "$source_dir/deploy/seoul-dashboard-firewall.service" /etc/systemd/system/seoul-dashboard-firewall.service
cat > /etc/seoul-dashboard.nft <<NFT
table inet seoul_dashboard {
 chain protect_dashboard {
  type filter hook input priority -5; policy accept;
  tcp dport 8790 iifname "lo" accept
  tcp dport 8790 iifname "tailscale0" ip saddr { $1, $2, $3 } accept
  tcp dport 8790 counter drop
 }
}
NFT
chmod 644 /etc/seoul-dashboard.nft
/usr/sbin/nft -c -f /etc/seoul-dashboard.nft
systemctl daemon-reload
systemctl enable --now seoul-dashboard-firewall.service
systemctl enable --now seoul-dashboard.service
