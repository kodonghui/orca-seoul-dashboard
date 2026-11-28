"""Read-only HTTP entry point. Default bind is the approved Tailscale address."""
import argparse
import json
import logging
import os
import re
import secrets
import stat
import sqlite3
import socket
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit
from . import files, metrics, usage_api

HOSTS = frozenset(('orca-seoul.tail59da22.ts.net:8790','100.106.175.110:8790'))
CLIENTS = ('100.70.241.73','100.92.193.101','100.74.170.90')
RULE_NAMES = {'disk_used_pct':'디스크 사용률','inode_used_pct':'inode 사용률','mem_available_pct':'가용 메모리','cpu_busy_pct':'CPU 사용률','cpu_steal_pct':'CPU steal','psi_memory':'메모리 압박','psi_cpu':'CPU 압박','oom_kill':'메모리 강제 종료','disk_forecast':'디스크 소진 예상'}
TITLES = {'misdirected_host':'이 주소로는 열 수 없습니다', 'invalid_param':'요청 값이 올바르지 않습니다', 'not_found':'이 항목은 더 이상 없습니다', 'path_unavailable':'열 수 없는 경로입니다', 'not_previewable':'이미지로 보일 수 없는 파일입니다', 'method_not_allowed':'허용하지 않는 요청입니다', 'data_not_ready':'데이터를 준비하는 중입니다', 'internal':'문제가 생겼습니다. 다시 시도해 주세요'}


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z') if ts is not None else None


def summary(db, now):
    row=db.execute('SELECT * FROM host_sample ORDER BY ts DESC LIMIT 1').fetchone()
    alerts=db.execute('SELECT * FROM alert WHERE resolved_at IS NULL ORDER BY opened_at DESC').fetchall()
    def val(key): return row[key] if row else None
    def level(prefix):
        matched=[a['level'] for a in alerts if a['rule_id'].startswith(prefix) or (prefix=='mem' and a['rule_id'] in ('oom_kill','psi_memory'))]
        return 'critical' if 'critical' in matched else 'warning' if matched else 'ok'
    at=iso(val('ts'))
    stale=max(0,int((now-row['ts'])//60)) if row else 0
    refs=[{'alertId':a['alert_id'],'ruleId':a['rule_id'],'name':RULE_NAMES.get(a['rule_id'],a['rule_id']),'level':a['level']} for a in alerts]
    opened=[dict(ref,openedAt=iso(a['opened_at']),lastValue=a['last_value'],threshold=a['threshold'],unit='count' if a['rule_id']=='oom_kill' else 'days' if a['rule_id']=='disk_forecast' else 'pct',detail=a['detail']) for ref,a in zip(refs,alerts)]
    avail,total=val('mem_available_bytes'),val('mem_total_bytes')
    used,davail,dtotal=val('disk_used_bytes'),val('disk_avail_bytes'),val('disk_total_bytes')
    result={'status':'unknown' if row is None or now-row['ts']>180 else ('critical' if any(a['level']=='critical' for a in alerts) else 'warning' if alerts else 'ok'),
            'reasons':refs[:3], 'moreReasons':max(0,len(refs)-3), 'asOf':at, 'staleMinutes':stale, 'openAlerts':opened,
            'cards':{'cpu':{'busyPct':val('cpu_busy_pct'),'stealPct':val('cpu_steal_pct'),'level':level('cpu'),'measuredAt':at},
                     'memory':{'availableBytes':avail,'totalBytes':total,'availablePct':100*avail/total if total and avail is not None else None,'level':level('mem'),'measuredAt':at},
                     'disk':{'usedPct':100*used/(used+davail) if used is not None and davail is not None and used+davail else None,'availBytes':davail,'totalBytes':dtotal,'level':level('disk'),'measuredAt':at},
                     'load':{'load1':val('load1'),'load5':val('load5'),'load15':val('load15'),'cores':6,'measuredAt':at},
                     'pressure':{'cpuSomeAvg60':val('psi_cpu_some_avg60'),'memSomeAvg60':val('psi_mem_some_avg60'),'ioSomeAvg60':val('psi_io_some_avg60'),'level':level('psi'),'measuredAt':at}}}
    if result['status']=='unknown': result['unknownReason']='no_samples' if row is None else 'collector_stale'
    return result


class Handler(BaseHTTPRequestHandler):
    server_version = 'SeoulDashboard'
    sys_version = ''
    timeout = 15
    def handle_one_request(self):
        # A total header deadline prevents a byte-at-a-time client retaining a slot.
        def expire():
            try: self.connection.shutdown(socket.SHUT_RDWR)
            except OSError: pass
        self.header_timer = threading.Timer(10, expire)
        self.header_timer.daemon = True
        self.header_timer.start()
        try: super().handle_one_request()
        finally: self.header_timer.cancel()
    def parse_request(self):
        try: return super().parse_request()
        finally: self.header_timer.cancel()
    def log_message(self, *args): pass
    def __getattr__(self, name):
        if name.startswith('do_'): return self.reject
        raise AttributeError(name)
    def send_body(self, status, body, content_type, headers=None):
        self.send_response(status)
        self.send_header('Content-Type',content_type)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        for key,value in (headers or {}).items(): self.send_header(key,value)
        self.end_headers()
        if self.command != 'HEAD': self.wfile.write(body)
    def json(self,status,obj,headers=None):
        self.send_body(status,json.dumps(obj,ensure_ascii=False,allow_nan=False).encode(),'application/json; charset=utf-8',headers)
    def problem(self,status,code,detail=None,headers=None):
        trace=secrets.token_hex(8)
        logging.warning('request error %s %s',code,trace)
        obj={'title':TITLES[code],'status':status,'code':code,'traceId':trace}
        if detail: obj['detail']=detail
        self.send_body(status,json.dumps(obj,ensure_ascii=False).encode(),'application/problem+json; charset=utf-8',headers)
    def allowed(self):
        hosts=self.headers.get_all('Host',[])
        if len(hosts)!=1 or hosts[0] not in self.server.allowed_hosts:
            self.problem(421,'misdirected_host'); return False
        return True
    def reject(self):
        if self.allowed(): self.problem(405,'method_not_allowed',headers={'Allow':'GET, HEAD'})
    do_POST=do_PUT=do_DELETE=do_PATCH=do_OPTIONS=do_TRACE=do_CONNECT=reject
    def do_HEAD(self): self.do_GET()
    def do_GET(self):
        if not self.allowed(): return
        try:
            self.route()
        except files.InvalidPath:
            self.problem(400,'invalid_param','path')
        except files.Unavailable:
            self.problem(404,'path_unavailable')
        except (sqlite3.Error, OSError):
            self.problem(503,'data_not_ready',headers={'Retry-After':'10'})
        except Exception:
            self.problem(500,'internal')
    def route(self):
        parsed=urlsplit(self.path)
        page=parsed.path=='/' or bool(re.fullmatch(r'/(?:resources|projects|browse|file)(?:/[A-Za-z0-9:._%-]+)?',parsed.path)) or parsed.path in ('/disk','/alerts','/collector')
        if page or parsed.path=='/app.js':
            asset=Path(__file__).resolve().parent.parent/'web'/('index.html' if page else 'app.js')
            self.send_body(200,asset.read_bytes(),'text/html; charset=utf-8' if page else 'text/javascript; charset=utf-8',{'Content-Security-Policy':"default-src 'self'; img-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'"}); return
        assets = {'/manifest.webmanifest': ('manifest.webmanifest', 'application/manifest+json'),
                  '/icon-180.png': ('icon-180.png', 'image/png'),
                  '/icon-192.png': ('icon-192.png', 'image/png'),
                  '/icon-512.png': ('icon-512.png', 'image/png')}
        if parsed.path in assets:
            name, content_type = assets[parsed.path]
            self.send_body(200, (Path(__file__).resolve().parent.parent/'web'/name).read_bytes(), content_type); return
        query=parse_qs(parsed.query,keep_blank_values=True)
        uri='file:'+quote(str(self.server.db_path),safe='/')+'?mode=ro'
        db=sqlite3.connect(uri,uri=True,timeout=2)
        db.row_factory=sqlite3.Row
        try:
            # Hold a single WAL snapshot while assembling a response.
            db.execute('BEGIN')
            if parsed.path=='/api/projects':
                from .catalog_api import projects
                self.json(200,projects(db)); return
            if parsed.path.startswith('/api/projects/'):
                from .catalog_api import project
                ident=unquote(parsed.path[len('/api/projects/'):])
                if not re.fullmatch(r'[A-Za-z0-9:._-]{1,128}',ident): self.problem(400,'invalid_param','repoId'); return
                value=project(db,ident)
                if value is None: self.problem(404,'not_found'); return
                self.json(200,value); return
            if parsed.path=='/api/bots':
                from .catalog_api import bots
                self.json(200,bots(db,time.time())); return
            if parsed.path=='/api/disk':
                from .disk_api import disk
                self.json(200,disk(db,summary(db,time.time()))); return
            if parsed.path=='/api/services/failed':
                check=db.execute("SELECT last_ok_at FROM collector_job WHERE job='units'").fetchone()
                units=db.execute('SELECT scope,unit,failed_since FROM failed_unit ORDER BY scope,unit').fetchall()
                self.json(200,{'checkedAt':iso(check['last_ok_at']) if check else None,'items':[{'scope':r['scope'],'unit':r['unit'],'failedSince':iso(r['failed_since'])} for r in units]}); return
            if parsed.path=='/api/collector':
                resources=db.execute("SELECT AVG(cpu_pct),AVG(rss_bytes) FROM usage_sample JOIN usage_bucket USING(bucket_id) WHERE kind='collector' AND ts>=?",(int(time.time())-3600,)).fetchone()
                rows={r['job']:r for r in db.execute('SELECT * FROM collector_job')}
                jobs=[]
                for name in ('host','usage','catalog','sizes','units','cleanup','rollup','prune','forecast','backfill'):
                    r=rows.get(name)
                    jobs.append({'job':name,'lastOkAt':iso(r['last_ok_at']) if r else None,'lastErrorCode':r['last_error_code'] if r else None,'lastErrorAt':iso(r['last_error_at']) if r else None,'lastDurationMs':r['last_duration_ms'] if r else None})
                self.json(200,{'self':{'cpuPctAvg1h':resources[0],'rssBytes':int(resources[1]) if resources[1] is not None else None},'jobs':jobs}); return
            if parsed.path=='/api/alerts':
                states=query.get('state',['all']); limits=query.get('limit',['100'])
                if len(states)!=1 or states[0] not in ('open','all'): self.problem(400,'invalid_param','state'); return
                if len(limits)!=1 or not limits[0].isascii() or not limits[0].isdigit() or not 1<=int(limits[0])<=500: self.problem(400,'invalid_param','limit'); return
                rows=db.execute('SELECT * FROM alert WHERE resolved_at IS NULL OR resolved_at>=? ORDER BY opened_at DESC',(int(time.time())-90*86400,)).fetchall()
                opened=[]; closed=[]
                for a in rows:
                    item={'alertId':a['alert_id'],'ruleId':a['rule_id'],'name':RULE_NAMES.get(a['rule_id'],a['rule_id']),'level':a['level'],'openedAt':iso(a['opened_at']),'threshold':a['threshold'],'unit':'count' if a['rule_id']=='oom_kill' else 'days' if a['rule_id']=='disk_forecast' else 'pct','detail':a['detail']}
                    if a['resolved_at'] is None: item['lastValue']=a['last_value']; opened.append(item)
                    elif states[0]=='all': item.update(resolvedAt=iso(a['resolved_at']),peakValue=a['peak_value']); closed.append(item)
                self.json(200,{'open':opened,'closed':closed[:int(limits[0])],'total':len(opened)+len(closed)}); return
            if parsed.path == '/api/usage' or parsed.path.startswith('/api/usage/'):
                period=query.get('range',[])
                valid_ranges=('1h','24h','7d') if parsed.path=='/api/usage' else tuple(metrics.RANGES)
                if len(period)!=1 or period[0] not in valid_ranges: self.problem(400,'invalid_param','range'); return
                if parsed.path=='/api/usage':
                    sort=query.get('sort',['cpu'])
                    if len(sort)!=1 or sort[0] not in ('cpu','memory'): self.problem(400,'invalid_param','sort'); return
                    self.json(200,usage_api.ranking(db,period[0],sort[0],time.time())); return
                ident=parsed.path.rsplit('/',1)[-1]
                if not ident.isascii() or not ident.isdigit() or not 1<=int(ident)<=2147483647: self.problem(400,'invalid_param','bucketId'); return
                value=usage_api.detail(db,int(ident),period[0],time.time())
                if value is None: self.problem(404,'not_found'); return
                self.json(200,value); return
            if parsed.path=='/api/metrics':
                period=query.get('range',[]); group=query.get('group',[])
                if len(period)!=1 or period[0] not in metrics.RANGES: self.problem(400,'invalid_param','range'); return
                if len(group)!=1 or group[0] not in metrics.GROUPS: self.problem(400,'invalid_param','group'); return
                self.json(200,metrics.series(db,period[0],group[0],time.time())); return
            if parsed.path=='/api/summary':
                self.json(200,summary(db,time.time())); return
            if parsed.path.startswith('/api/browse/'):
                root_id=unquote(parsed.path[len('/api/browse/'):])
                if not re.fullmatch(r'[A-Za-z0-9:._-]{1,200}',root_id): self.problem(400,'invalid_param','rootId'); return
                row=db.execute('SELECT path,display_name FROM workspace WHERE workspace_id=? AND removed_at IS NULL',(root_id,)).fetchone()
                if row is None or not files.allowed_root(row['path'],self.server.allowed_roots): raise files.Unavailable()
                if len(query.get('path',[''])) != 1: raise files.InvalidPath()
                path=query.get('path',[''])[0]
                fd,unused=files.safe_open(row['path'],path,directory=True,allowed_roots=self.server.allowed_roots)
                entries=[]
                try:
                    with os.scandir(fd) as listing:
                        for item in listing:
                            if files.excluded(item.name): continue
                            try:
                                st=item.stat(follow_symlinks=False)
                            except OSError: continue
                            if stat.S_ISREG(st.st_mode) and st.st_nlink != 1: continue
                            typ='link' if stat.S_ISLNK(st.st_mode) else 'dir' if stat.S_ISDIR(st.st_mode) else 'file'
                            size=st.st_size if typ=='file' else None
                            status='ok' if typ=='file' else 'pending'; measured=None
                            if typ=='dir':
                                measured_row=db.execute('SELECT bytes,status,measured_at FROM folder_size WHERE path=?',(os.path.join(row['path'],path,item.name),)).fetchone()
                                if measured_row:
                                    size,status,measured=measured_row['bytes'],measured_row['status'],iso(measured_row['measured_at'])
                            entries.append({'name':item.name,'type':typ,'bytes':size,'sizeStatus':status,'measuredAt':measured,'modifiedAt':iso(st.st_mtime)})
                finally: os.close(fd)
                entries.sort(key=lambda item:(item['type']!='dir',item['name']))
                self.json(200,{'root':{'rootId':root_id,'label':row['display_name'],'path':str(row['path']).replace(str(Path.home()),'~',1) if str(row['path']).startswith(str(Path.home())+'/') else row['path']},'relPath':path,'truncated':len(entries)>2000,'entries':entries[:2000]}); return
            for endpoint in ('preview','image'):
                prefix='/api/'+endpoint+'/'
                if not parsed.path.startswith(prefix): continue
                root_id=unquote(parsed.path[len(prefix):])
                if not re.fullmatch(r'[A-Za-z0-9:._-]{1,200}',root_id): self.problem(400,'invalid_param','rootId'); return
                row=db.execute('SELECT path FROM workspace WHERE workspace_id=? AND removed_at IS NULL',(root_id,)).fetchone()
                if row is None or not files.allowed_root(row['path'],self.server.allowed_roots): raise files.Unavailable()
                if len(query.get('path',[])) != 1 or not query['path'][0]: raise files.InvalidPath()
                path=query['path'][0]
                info,kind,data,extra=files.read_preview(row['path'],path,self.server.preview_max,allowed_roots=self.server.allowed_roots)
                if endpoint=='image':
                    if kind!='image': self.problem(415,'not_previewable'); return
                    self.send_body(200,data,extra,{'Content-Disposition':'inline','Content-Security-Policy':"sandbox; default-src 'none'; style-src 'unsafe-inline'"}); return
                value={'name':Path(path).name,'relPath':path,'bytes':info.st_size,'modifiedAt':iso(info.st_mtime),'kind':kind,'text':data if kind=='text' else None,'imageUrl':('/api/image/'+quote(root_id,safe='')+'?path='+quote(path,safe='')) if kind=='image' else None,'reason':extra if kind=='none' else None}
                self.json(200,value,{'Content-Disposition':'inline'}); return
            self.problem(404,'not_found')
        finally:
            db.close()


class BoundedHTTPServer(ThreadingHTTPServer):
    max_connections = 32

    def __init__(self, *args, **kwargs):
        self.slots = threading.BoundedSemaphore(self.max_connections)
        super().__init__(*args, **kwargs)

    def verify_request(self, request, client_address):
        address=client_address[0]
        if address in ('127.0.0.1','100.106.175.110'):
            return True
        try:
            if self.canary_file.exists():
                lines=self.canary_file.read_text().splitlines()
                return lines == list(self.allowed_clients) and address == lines[0]
        except OSError:
            return False
        return address in self.allowed_clients

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


def make_server(db_path, bind='100.106.175.110', port=8790, hosts=HOSTS, preview_max=files.MAX_BYTES, roots=None, clients=CLIENTS):
    server=BoundedHTTPServer((bind,port),Handler)
    server.db_path=Path(db_path)
    server.allowed_hosts=frozenset(hosts)
    server.allowed_clients=tuple(clients)
    server.canary_file=Path('/etc/seoul-dashboard-canary')
    server.preview_max=preview_max
    server.allowed_roots=tuple(roots) if roots is not None else (Path.home()/'.local/share/orca/workspaces',Path.home()/'orca/workspaces',Path.home()/'.orca/bots')
    return server


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--db',type=Path,default=Path.home()/'.local/state/seoul-dashboard/dashboard.db')
    parser.add_argument('--bind',default='100.106.175.110')
    parser.add_argument('--port',type=int,default=8790)
    parser.add_argument('--host',action='append')
    args=parser.parse_args()
    with make_server(args.db,args.bind,args.port,args.host or HOSTS) as server:
        server.serve_forever()

if __name__=='__main__': main()
