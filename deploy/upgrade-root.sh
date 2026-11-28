#!/bin/sh
# Execute only the independently verified root-owned copy.
set -eu
umask 022
PATH=/usr/sbin:/usr/bin:/sbin:/bin; export PATH
cd /
[ "$(id -u)" -eq 0 ] || { echo 'root required' >&2; exit 1; }
[ "$0" = /root/seoul-dashboard-release/upgrade-root.sh ] && [ "$(stat -c '%u:%a' "$0")" = '0:700' ] && [ "$(stat -c '%u:%a' /root/seoul-dashboard-release)" = '0:700' ] || { echo 'Use verified root-owned copy' >&2; exit 1; }
[ "$#" -eq 2 ] || { echo 'Supply ARCHIVE APPROVED_SHA256' >&2; exit 1; }
archive=$1; digest=$2
case "$archive" in /*) ;; *) echo 'Archive path must be absolute' >&2; exit 1;; esac
[ -d /opt/seoul-dashboard ] && [ ! -L /opt/seoul-dashboard ] && [ -f /etc/systemd/system/seoul-dashboard.service ] || { echo 'Installation missing' >&2; exit 1; }
stage=$(mktemp -d /root/seoul-dashboard-upgrade.XXXXXX)
backup=/opt/seoul-dashboard.previous
unit_backup=/opt/seoul-dashboard.previous-service-unit
[ ! -e "$unit_backup" ] && [ ! -L "$unit_backup" ] || { echo 'Previous unit backup exists; inspect it first' >&2; rmdir "$stage"; exit 1; }
[ ! -e "$backup" ] && [ ! -L "$backup" ] || { echo 'Previous backup exists; inspect it first' >&2; rmdir "$stage"; exit 1; }
changed=0
cleanup() {
 result=$?
 trap '' HUP INT TERM
 trap - EXIT
 if [ "$result" -ne 0 ]; then echo "Upgrade failed (status $result)" >&2; fi
 if [ "$changed" -eq 1 ] && [ "$result" -ne 0 ]; then
   systemctl stop seoul-dashboard.service || true
   if [ -d "$backup" ]; then
     rm -rf -- /opt/seoul-dashboard
     mv -- "$backup" /opt/seoul-dashboard
   fi
   rm -f -- "$unit_backup"
   cp -- "$stage/old.service" /etc/systemd/system/seoul-dashboard.service
   systemctl daemon-reload || true
   systemctl start seoul-dashboard.service || echo 'Rollback service start failed' >&2
 fi
 rm -rf -- "$stage"
 exit "$result"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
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
chmod 755 "$stage/tree"
cp -- /etc/systemd/system/seoul-dashboard.service "$stage/old.service"
orca_uid=$(id -u orca)
sed "s/@ORCA_UID@/$orca_uid/g" "$stage/tree/deploy/seoul-dashboard.service" > "$stage/new.service"
changed=1
systemctl stop seoul-dashboard.service
mv -- /opt/seoul-dashboard "$backup"
mv -- "$stage/tree" /opt/seoul-dashboard
install -m 644 "$stage/new.service" /etc/systemd/system/seoul-dashboard.service
systemctl daemon-reload
systemctl restart seoul-dashboard.service
# Type=simple may briefly report active before the new process fails or restarts.
pid=$(systemctl show --property=MainPID --value seoul-dashboard.service)
case "$pid" in ''|*[!0-9]*|0) echo 'Invalid service MainPID' >&2; exit 1;; esac
# Allow the process time to open its HTTP listener while still checking PID.
ready=0
for attempt in 1 2 3 4 5; do
  sleep 1
  systemctl is-active --quiet seoul-dashboard.service || { echo 'Service inactive during health check' >&2; exit 1; }
  [ "$(systemctl show --property=MainPID --value seoul-dashboard.service)" = "$pid" ] || { echo 'Service restarted during readiness check' >&2; exit 1; }
  if /usr/bin/python3 -I -c 'import http.client; c=http.client.HTTPConnection("100.106.175.110",8790,timeout=2); c.request("GET","/manifest.webmanifest"); r=c.getresponse(); r.read(); c.close(); raise SystemExit(0 if r.status == 200 else 1)' 2>/dev/null; then ready=1; break; fi
done
[ "$ready" -eq 1 ] || { echo 'HTTP readiness timed out' >&2; exit 1; }
for attempt in 1 2 3 4 5; do
  sleep 1
  systemctl is-active --quiet seoul-dashboard.service || { echo 'Service inactive during health check' >&2; exit 1; }
  [ "$(systemctl show --property=MainPID --value seoul-dashboard.service)" = "$pid" ] || { echo 'Service restarted during health check' >&2; exit 1; }
  /usr/bin/python3 -I -c 'import http.client; c=http.client.HTTPConnection("100.106.175.110",8790,timeout=2); c.request("GET","/manifest.webmanifest"); r=c.getresponse(); r.read(); c.close(); raise SystemExit(0 if r.status == 200 else 1)' 2>/dev/null || { echo 'HTTP health check failed' >&2; exit 1; }
done
cp -- "$stage/old.service" "$unit_backup"
changed=0
echo 'Upgrade complete; previous code retained at /opt/seoul-dashboard.previous'
