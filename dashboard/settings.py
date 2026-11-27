"""Load explicitly configured, non-secret runtime settings."""
import math
import ipaddress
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
    expected={'disk_used_pct','inode_used_pct','mem_available_pct','cpu_busy_pct','cpu_steal_pct'}
    invalid.extend(sorted(expected-set(supplied)))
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


def allowed_clients(settings):
    clients=settings.get('server',{}).get('allowed_clients')
    try:
        if not isinstance(clients,list) or len(clients)!=3 or len(set(clients))!=3:
            raise ValueError()
        ips=[ipaddress.IPv4Address(item) for item in clients]
        if any(ip not in ipaddress.IPv4Network('100.64.0.0/10') for ip in ips):
            raise ValueError()
        return tuple(map(str,ips))
    except (TypeError, ValueError):
        raise ValueError('invalid client addresses') from None


def pressure_rules(settings):
    fields={'psi_memory':('psi_mem_some_avg60','psi_mem_full_avg60'),'psi_cpu':('psi_cpu_some_avg300','psi_cpu_some_avg60')}
    supplied=settings.get('pressure_rules',{})
    valid={}; invalid=[]
    if not isinstance(supplied,dict): return {},list(fields)
    for name,columns in fields.items():
        try:
            item=supplied[name]; minutes=item['minutes']; warn=item['warning']; crit=item['critical']
            if type(minutes) is not int or not 1<=minutes<=60 or any(type(x) not in (int,float) or not math.isfinite(x) or not 0<x<=100 for x in (warn,crit)):
                raise ValueError()
            valid[name]=(*columns,minutes,warn,crit)
        except (KeyError,TypeError,ValueError): invalid.append(name)
    return valid,invalid


def forecast_rule(settings):
    try:
        rule=settings['forecast_rule']; warning=rule['warning_days']; critical=rule['critical_days']
        if any(type(x) not in (int,float) or not math.isfinite(x) or x<=0 for x in (warning,critical)) or critical>=warning:
            raise ValueError()
        return (warning,critical),[]
    except (KeyError,TypeError,ValueError): return None,['disk_forecast']
