"""R05: owner-issued node identities, telemetry and scoped task leases."""
import hashlib
import hmac
import json
import re
import secrets
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS compute_nodes(
 id TEXT PRIMARY KEY, name TEXT NOT NULL, token_hash TEXT NOT NULL,
 capabilities TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1,
 last_seen INTEGER, telemetry TEXT NOT NULL DEFAULT '{}', created INTEGER NOT NULL);
"""
ALLOWED = frozenset({"voxel.anatomy"})

def init(c):
    c.executescript(SCHEMA)

def issue(c,name,capabilities):
    if not isinstance(name,str) or not 1<=len(name.strip())<=120:
        raise ValueError("invalid node name")
    if not isinstance(capabilities,list) or not capabilities or any(not isinstance(x,str) or x not in ALLOWED for x in capabilities):
        raise ValueError("unsupported capabilities")
    ident=secrets.token_hex(16)
    token=secrets.token_urlsafe(32)
    with c:
        c.execute("INSERT INTO compute_nodes(id,name,token_hash,capabilities,created) VALUES(?,?,?,?,?)",
                  (ident,name.strip(),hashlib.sha256(token.encode()).hexdigest(),json.dumps(sorted(set(capabilities))),int(time.time())))
    return {"id":ident,"token":token}

def authenticate(c,header):
    if not isinstance(header,str):
        return None
    match=re.fullmatch(r"Bearer ([a-f0-9]{32})\.([A-Za-z0-9_-]{43})",header)
    if match is None:
        return None
    ident,token=match.groups()
    node=c.execute("SELECT * FROM compute_nodes WHERE id=? AND enabled=1",(ident,)).fetchone()
    if node is None or not hmac.compare_digest(node["token_hash"],hashlib.sha256(token.encode()).hexdigest()):
        return None
    return node

def heartbeat(c,ident,data,now=None):
    if not isinstance(data,dict) or set(data)-{"cpu_count","ram_total_mib","ram_available_mib","gpus"}:
        raise ValueError("invalid telemetry")
    for k in ("cpu_count","ram_total_mib","ram_available_mib"):
        if type(data.get(k)) is not int or not 0<=data[k]<=2**40:
            raise ValueError("invalid telemetry counter")
    if data["cpu_count"]<1 or data["ram_available_mib"]>data["ram_total_mib"]:
        raise ValueError("invalid resource values")
    gpus=data.get("gpus")
    if not isinstance(gpus,list) or len(gpus)>64:
        raise ValueError("invalid GPU list")
    for g in gpus:
        if not isinstance(g,dict) or set(g)!={"name","total_mib","used_mib"} or not isinstance(g["name"],str) or not 1<=len(g["name"])<=120:
            raise ValueError("invalid GPU")
        if any(type(g[k]) is not int or not 0<=g[k]<=2**30 for k in ("total_mib","used_mib")) or g["used_mib"]>g["total_mib"]:
            raise ValueError("invalid GPU memory")
    with c:
        c.execute("UPDATE compute_nodes SET last_seen=?,telemetry=? WHERE id=? AND enabled=1",
                  (int(time.time()) if now is None else now,json.dumps(data),ident))

def list_nodes(c,now=None):
    now=int(time.time()) if now is None else now
    rows=[]
    for row in c.execute("SELECT id,name,capabilities,enabled,last_seen,telemetry,created FROM compute_nodes ORDER BY created,id"):
        d=dict(row)
        for k in ("capabilities","telemetry"): d[k]=json.loads(d[k])
        d["online"]=bool(d["enabled"] and d["last_seen"] is not None and 0<=now-d["last_seen"]<=45)
        rows.append(d)
    return rows

def revoke(c,ident):
    with c:
        c.execute("UPDATE compute_nodes SET enabled=0 WHERE id=?",(ident,))
        c.execute("UPDATE work SET status='queued',worker=NULL,lease_token=NULL,lease_until=NULL,updated=? WHERE worker=? AND status='leased'",(int(time.time()),"node-"+ident))
