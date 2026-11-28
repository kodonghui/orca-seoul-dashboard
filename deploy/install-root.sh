#!/bin/sh
# Execute only a root-owned copy whose SHA-256 was independently approved.
set -eu
umask 022
PATH=/usr/sbin:/usr/bin:/sbin:/bin; export PATH
cd /
[ "$(id -u)" -eq 0 ] || { echo 'root required' >&2; exit 1; }
[ "$0" = /root/seoul-dashboard-release/install-root.sh ] && [ "$(stat -c '%u:%a' "$0")" = '0:700' ] && [ "$(stat -c '%u:%a' /root/seoul-dashboard-release)" = '0:700' ] || { echo 'Use the verified root-owned copy described in deployment-plan.md' >&2; exit 1; }
canary=0
if [ "${1:-}" = '--first-device' ]; then canary=1; shift; fi
[ "$#" -eq 5 ] || { echo 'Supply [--first-device] ARCHIVE APPROVED_SHA256 and three approved device IPs' >&2; exit 1; }
archive=$1; digest=$2; shift 2
case "$archive" in /*) ;; *) echo 'Archive path must be absolute' >&2; exit 1;; esac
/usr/bin/python3 -I - "$@" <<'PY'
import ipaddress,json,subprocess,sys
ips=[ipaddress.IPv4Address(x) for x in sys.argv[1:]]
if len(ips)!=3 or len(set(ips))!=3 or any(ip not in ipaddress.IPv4Network('100.64.0.0/10') for ip in ips):
    raise SystemExit('Expected three distinct Tailscale IPv4 addresses')
status=json.loads(subprocess.run(['/usr/bin/tailscale','status','--json'],capture_output=True,text=True,check=True,timeout=15).stdout)
by_name={p.get('DNSName','').split('.')[0]:p.get('TailscaleIPs',[]) for p in status.get('Peer',{}).values()}
if any(str(ip) not in by_name.get(name,[]) for name,ip in zip(('iphone-15-pro','elddlwkd','saltulux-desktop'),ips)):
    raise SystemExit('Addresses do not match the three approved devices')
PY
for item in /etc/seoul-dashboard.nft /etc/seoul-dashboard-canary /etc/systemd/system/seoul-dashboard.service /etc/systemd/system/seoul-dashboard-firewall.service /opt/seoul-dashboard /etc/seoul-dashboard; do
  [ ! -e "$item" ] && [ ! -L "$item" ] || { echo "Already exists: $item; refusing to overwrite" >&2; exit 1; }
done
if /usr/sbin/nft list table inet seoul_dashboard >/dev/null 2>&1; then echo 'Firewall table already exists' >&2; exit 1; fi
stage=$(mktemp -d /root/seoul-dashboard-stage.XXXXXX)
mutated=0
cleanup() {
  result=$?
  trap - EXIT HUP INT TERM
  if [ "$mutated" -eq 1 ] && [ "$result" -ne 0 ]; then
    systemctl disable --now seoul-dashboard.service 2>/dev/null || true
    systemctl disable --now seoul-dashboard-firewall.service 2>/dev/null || true
    if /usr/sbin/nft list table inet seoul_dashboard >/dev/null 2>&1; then /usr/sbin/nft delete table inet seoul_dashboard || true; fi
    rm -f /etc/systemd/system/seoul-dashboard.service /etc/systemd/system/seoul-dashboard-firewall.service /etc/seoul-dashboard.nft /etc/seoul-dashboard-canary
    rm -rf -- /opt/seoul-dashboard /etc/seoul-dashboard
    systemctl daemon-reload || true
  fi
  rm -rf -- "$stage"
  exit "$result"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
# Only bytes matching an independently approved digest are extracted; no Git,
# Python imports, archive helpers, or configuration from the checkout run as root.
/usr/bin/python3 -I - "$archive" "$digest" "$stage" <<'PY'
import hashlib,io,os,re,stat,sys,tarfile
from pathlib import Path,PurePosixPath
source,digest,stage=sys.argv[1:]
if not re.fullmatch('[0-9a-f]{64}',digest): raise SystemExit('Invalid approved SHA-256')
fd=os.open(source,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
with os.fdopen(fd,'rb') as f:
    info=os.fstat(f.fileno())
    if not stat.S_ISREG(info.st_mode) or info.st_size>67108864: raise SystemExit('Invalid archive file')
    data=f.read(67108865)
if len(data)>67108864 or hashlib.sha256(data).hexdigest()!=digest: raise SystemExit('Archive SHA-256 mismatch')
tree=Path(stage)/'tree';tree.mkdir(mode=0o700)
seen=set();total=0
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as tar:
    for member in tar:
        name=member.name; parts=PurePosixPath(name).parts
        if (not member.isfile() or not parts or parts[0] not in ('dashboard','db','config','web','deploy')
            or name.startswith('/') or any(part in ('','.','..') for part in name.split('/')) or name in seen):
            raise SystemExit('Unsupported archive entry')
        seen.add(name); total+=member.size
        if total>67108864: raise SystemExit('Archive too large')
        target=tree.joinpath(*parts);target.parent.mkdir(parents=True,exist_ok=True)
        with tar.extractfile(member) as src, target.open('xb') as dst:
            while True:
                chunk=src.read(1048576)
                if not chunk: break
                dst.write(chunk)
        target.chmod(0o755 if member.mode & 0o111 else 0o644)
for folder in ('dashboard','db','config','web','deploy'):
    if not (tree/folder).is_dir(): raise SystemExit('Missing release folder')
PY
# Create the user's DB directory without root traversing or changing a user-owned tree.
runuser -u orca -- /usr/bin/install -d -m 700 /home/orca/.local/state/seoul-dashboard
mutated=1
install -d -o root -g root -m 755 /opt/seoul-dashboard /etc/seoul-dashboard
for item in dashboard db config web deploy; do cp -a "$stage/tree/$item" /opt/seoul-dashboard/; done
sed "s/^allowed_clients = .*/allowed_clients = [\"$1\", \"$2\", \"$3\"]/" "$stage/tree/config/dashboard.toml" > /etc/seoul-dashboard/config.toml
chmod 644 /etc/seoul-dashboard/config.toml
orca_uid=$(id -u orca)
sed "s/@ORCA_UID@/$orca_uid/g" "$stage/tree/deploy/seoul-dashboard.service" > /etc/systemd/system/seoul-dashboard.service
chmod 644 /etc/systemd/system/seoul-dashboard.service
install -m 644 "$stage/tree/deploy/seoul-dashboard-firewall.service" /etc/systemd/system/seoul-dashboard-firewall.service
allowed_ips="$1, $2, $3"
if [ "$canary" -eq 1 ]; then
  allowed_ips="$1"
  printf '%s\n%s\n%s\n' "$1" "$2" "$3" > /etc/seoul-dashboard-canary
  chmod 644 /etc/seoul-dashboard-canary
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
mutated=0
