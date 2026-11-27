"""Read-only HTTP entry point. Default bind is the approved Tailscale address."""
import argparse
import json
import logging
import os
import secrets
import stat
import sqlite3
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit
from . import files, metrics

HOSTS = frozenset(('orca-seoul.tail59da22.ts.net:8790','100.106.175.110:8790'))
TITLES = {'misdirected_host':'이 주소로는 열 수 없습니다', 'invalid_param':'요청 값이 올바르지 않습니다', 'not_found':'이 항목은 더 이상 없습니다', 'path_unavailable':'열 수 없는 경로입니다', 'not_previewable':'이미지로 보일 수 없는 파일입니다', 'method_not_allowed':'허용하지 않는 요청입니다', 'data_not_ready':'데이터를 준비하는 중입니다', 'internal':'문제가 생겼습니다. 다시 시도해 주세요'}


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z') if ts is not None else None


def summary(db, now):
    row=db.execute('SELECT * FROM host_sample ORDER BY ts DESC LIMIT 1').fetchone()
    alerts=db.execute('SELECT * FROM alert WHERE resolved_at IS NULL ORDER BY opened_at DESC').fetchall()
    def val(key): return row[key] if row else None
    def level(prefix):
        matched=[a['level'] for a in alerts if a['rule_id'].startswith(prefix)]
        return 'critical' if 'critical' in matched else 'warning' if matched else 'ok'
    at=iso(val('ts'))
    stale=max(0,int((now-row['ts'])//60)) if row else 0
    refs=[{'alertId':a['alert_id'],'ruleId':a['rule_id'],'name':a['rule_id'],'level':a['level']} for a in alerts]
    opened=[dict(ref,openedAt=iso(a['opened_at']),lastValue=a['last_value'],threshold=a['threshold'],unit='count' if a['rule_id']=='oom_kill' else 'pct',detail=a['detail']) for ref,a in zip(refs,alerts)]
    avail,total=val('mem_available_bytes'),val('mem_total_bytes')
    used,davail,dtotal=val('disk_used_bytes'),val('disk_avail_bytes'),val('disk_total_bytes')
    result={'status':'unknown' if row is None or stale>3 else ('critical' if any(a['level']=='critical' for a in alerts) else 'warning' if alerts else 'ok'),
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
    def log_message(self, *args): pass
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
        query=parse_qs(parsed.query,keep_blank_values=True)
        uri='file:'+quote(str(self.server.db_path),safe='/')+'?mode=ro'
        db=sqlite3.connect(uri,uri=True,timeout=2)
        db.row_factory=sqlite3.Row
        try:
            if parsed.path=='/api/metrics':
                period=query.get('range',[]); group=query.get('group',[])
                if len(period)!=1 or period[0] not in metrics.RANGES: self.problem(400,'invalid_param','range'); return
                if len(group)!=1 or group[0] not in metrics.GROUPS: self.problem(400,'invalid_param','group'); return
                self.json(200,metrics.series(db,period[0],group[0],time.time())); return
            if parsed.path=='/api/summary':
                self.json(200,summary(db,time.time())); return
            if parsed.path.startswith('/api/browse/'):
                root_id=unquote(parsed.path[len('/api/browse/'):])
                row=db.execute('SELECT path,display_name FROM workspace WHERE workspace_id=? AND removed_at IS NULL',(root_id,)).fetchone()
                if row is None: raise files.Unavailable()
                if len(query.get('path',[''])) != 1: raise files.InvalidPath()
                path=query.get('path',[''])[0]
                fd,unused=files.safe_open(row['path'],path,directory=True)
                entries=[]
                try:
                    with os.scandir(fd) as listing:
                        for item in listing:
                            if files.excluded(item.name): continue
                            try:
                                st=item.stat(follow_symlinks=False)
                            except OSError: continue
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
                row=db.execute('SELECT path FROM workspace WHERE workspace_id=? AND removed_at IS NULL',(root_id,)).fetchone()
                if row is None: raise files.Unavailable()
                if len(query.get('path',[])) != 1: raise files.InvalidPath()
                path=query['path'][0]
                info,kind,data,extra=files.read_preview(row['path'],path)
                if endpoint=='image':
                    if kind!='image': self.problem(415,'not_previewable'); return
                    self.send_body(200,data,extra,{'Content-Disposition':'inline','Content-Security-Policy':"sandbox; default-src 'none'; style-src 'unsafe-inline'"}); return
                value={'name':Path(path).name,'relPath':path,'bytes':info.st_size,'modifiedAt':iso(info.st_mtime),'kind':kind,'text':data if kind=='text' else None,'imageUrl':('/api/image/'+quote(root_id,safe='')+'?path='+quote(path,safe='')) if kind=='image' else None,'reason':extra if kind=='none' else None}
                self.json(200,value); return
            self.problem(404,'not_found')
        finally:
            db.close()


def make_server(db_path, bind='100.106.175.110', port=8790, hosts=HOSTS):
    server=ThreadingHTTPServer((bind,port),Handler)
    server.db_path=Path(db_path)
    server.allowed_hosts=frozenset(hosts)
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
