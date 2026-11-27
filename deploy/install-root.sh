#!/bin/sh
# Run only after release approval and after QA creates deploy/RELEASE_READY.
set -eu
[ "$(id -u)" -eq 0 ] || { echo 'root required' >&2; exit 1; }
canary=0
if [ "$#" -eq 4 ] && [ "$1" = '--first-device' ]; then canary=1; shift; fi
[ "$#" -eq 3 ] || { echo 'Supply [--first-device] and the verified IPv4 addresses of iphone-15-pro, elddlwkd, saltulux-desktop in that order.' >&2; exit 1; }
source_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
[ -f "$source_dir/deploy/RELEASE_READY" ] || { echo 'Release gate is not passed; installation refused.' >&2; exit 1; }
release_commit=$(tr -d '\r\n' < "$source_dir/deploy/RELEASE_READY")
printf '%s' "$release_commit" | grep -Eq '^[0-9a-f]{40}$' || { echo 'Invalid release commit marker' >&2; exit 1; }
/usr/bin/python3 - "$@" <<'PY'
import ipaddress,json,subprocess,sys
ips=[ipaddress.IPv4Address(x) for x in sys.argv[1:]]
if len(set(ips)) != 3 or any(ip not in ipaddress.IPv4Network('100.64.0.0/10') for ip in ips):
    raise SystemExit('Expected three distinct Tailscale IPv4 addresses')
status=json.loads(subprocess.run(['tailscale','status','--json'],capture_output=True,text=True,check=True,timeout=15).stdout)
peers=status.get('Peer',{}).values()
by_name={p.get('DNSName','').split('.')[0]:p.get('TailscaleIPs',[]) for p in peers}
names=('iphone-15-pro','elddlwkd','saltulux-desktop')
if any(str(ip) not in by_name.get(name,[]) for name,ip in zip(names,ips)):
    raise SystemExit('Addresses do not match the three approved devices')
PY
for item in /etc/seoul-dashboard.nft /etc/seoul-dashboard-canary /etc/systemd/system/seoul-dashboard.service /etc/systemd/system/seoul-dashboard-firewall.service /home/orca/.local/opt/seoul-dashboard /home/orca/.config/seoul-dashboard/config.toml; do
  [ ! -e "$item" ] || { echo "Already exists: $item; refusing to overwrite" >&2; exit 1; }
done
[ -d /home/orca ] || { echo 'Missing /home/orca' >&2; exit 1; }
archive=$(mktemp)
stage=$(mktemp -d)
cleanup_stage() {
  rm -f -- "$archive"
  /usr/bin/python3 -c 'import shutil,sys; shutil.rmtree(sys.argv[1], ignore_errors=True)' "$stage"
}
trap 'cleanup_stage' EXIT
/usr/bin/python3 "$source_dir/deploy/export.py" "$source_dir" "$release_commit" > "$archive"
if /usr/sbin/nft list table inet seoul_dashboard >/dev/null 2>&1; then
  echo 'Firewall table already exists; refusing to overwrite' >&2; exit 1
fi
tar -xf "$archive" -C "$stage"
rollback_partial() {
  systemctl disable --now seoul-dashboard.service 2>/dev/null || true
  systemctl disable --now seoul-dashboard-firewall.service 2>/dev/null || true
  if /usr/sbin/nft list table inet seoul_dashboard >/dev/null 2>&1; then
    /usr/sbin/nft delete table inet seoul_dashboard || true
  fi
  rm -f /etc/systemd/system/seoul-dashboard.service /etc/systemd/system/seoul-dashboard-firewall.service /etc/seoul-dashboard.nft /etc/seoul-dashboard-canary
  systemctl daemon-reload || true
  # These paths were checked absent before this installation began.
  rm -f /home/orca/.config/seoul-dashboard/config.toml
  /usr/bin/python3 -c 'import shutil; shutil.rmtree("/home/orca/.local/opt/seoul-dashboard", ignore_errors=True)'
}
trap 'echo "Installation failed; removing new service and firewall configuration" >&2; rollback_partial; cleanup_stage' EXIT

install -d -o orca -g orca -m 700 /home/orca/.local/opt/seoul-dashboard /home/orca/.local/state/seoul-dashboard /home/orca/.config/seoul-dashboard
for item in dashboard db config web deploy; do cp -a "$stage/$item" /home/orca/.local/opt/seoul-dashboard/; done
rm -f -- "$archive"
chown -R orca:orca /home/orca/.local/opt/seoul-dashboard
install -o orca -g orca -m 600 "$stage/config/dashboard.toml" /home/orca/.config/seoul-dashboard/config.toml
orca_uid=$(id -u orca)
sed "s/@ORCA_UID@/$orca_uid/g" "$stage/deploy/seoul-dashboard.service" > /etc/systemd/system/seoul-dashboard.service
chmod 644 /etc/systemd/system/seoul-dashboard.service
install -m 644 "$stage/deploy/seoul-dashboard-firewall.service" /etc/systemd/system/seoul-dashboard-firewall.service
allowed_ips="$1, $2, $3"
if [ "$canary" -eq 1 ]; then
  allowed_ips="$1"
  printf '%s\n%s\n%s\n' "$1" "$2" "$3" > /etc/seoul-dashboard-canary
  chmod 600 /etc/seoul-dashboard-canary
fi
cat > /etc/seoul-dashboard.nft <<NFT
table inet seoul_dashboard {
 chain protect_dashboard {
  type filter hook input priority -5; policy accept;
  tcp dport 8790 iifname "lo" accept
  tcp dport 8790 iifname "tailscale0" ip saddr { $allowed_ips } accept
  tcp dport 8790 counter drop
 }
}
NFT
chmod 644 /etc/seoul-dashboard.nft
/usr/sbin/nft -c -f /etc/seoul-dashboard.nft
systemctl daemon-reload
systemctl enable --now seoul-dashboard-firewall.service
systemctl enable --now seoul-dashboard.service

cleanup_stage
trap - EXIT
