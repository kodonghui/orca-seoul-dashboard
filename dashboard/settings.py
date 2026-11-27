"""Load explicitly configured, non-secret runtime settings."""
import math
import tomllib
from pathlib import Path

DEFAULT = Path(__file__).resolve().parent.parent/'config/dashboard.toml'
USER = Path.home()/'.config/seoul-dashboard/config.toml'


def load(path=None):
    source=Path(path) if path is not None else USER if USER.exists() else DEFAULT
    with source.open('rb') as stream:
        return tomllib.load(stream)


def rules(settings):
    valid={}; invalid=[]
    supplied=settings.get('rules',{})
    if not isinstance(supplied,dict): return valid,['rules']
    for name,rule in supplied.items():
        try:
            minutes=rule['minutes']; warning=rule['warning']; critical=rule['critical']; method=rule['method']
            if name not in ('disk_used_pct','inode_used_pct','mem_available_pct','cpu_busy_pct','cpu_steal_pct') or type(minutes) is not int or not 1<=minutes<=60 or type(warning) not in (int,float) or type(critical) not in (int,float) or not math.isfinite(warning) or not math.isfinite(critical) or not 0<=warning<=100 or not 0<=critical<=100 or method not in ('all','avg','below') or (method=='below' and critical>=warning) or (method!='below' and critical<=warning):
                raise ValueError()
            valid[name]=(minutes,warning,critical,method)
        except (KeyError,TypeError,ValueError): invalid.append(name)
    return valid,invalid


def server_settings(settings):
    server=settings.get('server',{})
    hosts=server.get('allowed_hosts',[])
    cap=server.get('preview_max_bytes')
    if not isinstance(hosts,list) or not hosts or any(not isinstance(h,str) or not h or any(c in h for c in '\r\n/') for h in hosts):
        raise ValueError('invalid hosts')
    if type(cap) is not int or not 1<=cap<=1048576:
        raise ValueError('invalid preview size')
    return hosts,cap
