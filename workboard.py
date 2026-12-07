"""Durable local work board: atomic claims, leases and owner acceptance."""
import json
import secrets
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS work(
 id TEXT PRIMARY KEY, title TEXT NOT NULL, capability TEXT NOT NULL,
 payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued',
 worker TEXT, lease_token TEXT, lease_until INTEGER,
 attempts INTEGER NOT NULL DEFAULT 0, result TEXT,
 created INTEGER NOT NULL, updated INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS work_ready ON work(status, capability, created);
"""

class Conflict(ValueError):
    pass

def init(conn):
    conn.executescript(SCHEMA)

def _text(value, limit):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit:
        raise ValueError("invalid text")
    return value.strip()

def _json(value):
    if not isinstance(value, dict):
        raise ValueError("object required")
    encoded = json.dumps(value, allow_nan=False, ensure_ascii=False)
    if len(encoded.encode()) > 8192:
        raise ValueError("payload too large")
    return encoded

def enqueue(conn, title, capability, payload):
    title, capability, payload = _text(title, 120), _text(capability, 100), _json(payload)
    ident, now = secrets.token_hex(16), int(time.time())
    with conn:
        conn.execute("INSERT INTO work(id,title,capability,payload,created,updated) VALUES(?,?,?,?,?,?)",
                     (ident,title,capability,payload,now,now))
    return ident

def list_work(conn):
    fields = "id,title,capability,status,worker,lease_until,attempts,created,updated"
    return [dict(row) for row in conn.execute("SELECT "+fields+" FROM work ORDER BY created DESC,id LIMIT 200")]

def claim(conn, worker, capability, seconds=120, now=None, node_id=None):
    worker, capability = _text(worker, 100), _text(capability, 100)
    if type(seconds) is not int or not 10 <= seconds <= 3600:
        raise ValueError("invalid lease")
    now = int(time.time()) if now is None else now
    token = secrets.token_urlsafe(32)
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        if node_id is not None:
            node=conn.execute("SELECT capabilities FROM compute_nodes WHERE id=? AND enabled=1",(node_id,)).fetchone()
            if node is None or worker!="node-"+node_id or capability not in json.loads(node[0]):
                raise Conflict("node not authorized")
            if conn.execute("SELECT 1 FROM work WHERE worker=? AND status='leased' AND lease_until>?",(worker,now)).fetchone():
                return None
        conn.execute("UPDATE work SET status='queued',worker=NULL,lease_token=NULL,lease_until=NULL,updated=? WHERE status='leased' AND lease_until<=?",(now,now))
        row = conn.execute("SELECT id,title,payload FROM work WHERE status='queued' AND capability=? ORDER BY created,id LIMIT 1",(capability,)).fetchone()
        if row is None:
            return None
        conn.execute("UPDATE work SET status='leased',worker=?,lease_token=?,lease_until=?,attempts=attempts+1,updated=? WHERE id=?",(worker,token,now+seconds,now,row["id"]))
        return {"id":row["id"],"title":row["title"],"payload":json.loads(row["payload"]),"lease_token":token,"lease_until":now+seconds}

def submit(conn, ident, worker, token, result, now=None, node_id=None):
    result = _json(result)
    now = int(time.time()) if now is None else now
    with conn:
        if node_id is not None:
            conn.execute("BEGIN IMMEDIATE")
            if worker!="node-"+node_id or not conn.execute("SELECT 1 FROM compute_nodes WHERE id=? AND enabled=1",(node_id,)).fetchone():
                raise Conflict("node not authorized")
        cur = conn.execute("UPDATE work SET status='review',result=?,lease_token=NULL,lease_until=NULL,updated=? WHERE id=? AND status='leased' AND worker=? AND lease_token=? AND lease_until>?",(result,now,ident,worker,token,now))
        if cur.rowcount != 1:
            raise Conflict("invalid or expired lease")

def review(conn, ident, accept):
    if type(accept) is not bool:
        raise ValueError("boolean required")
    with conn:
        cur=conn.execute("UPDATE work SET status=?,updated=? WHERE id=? AND status='review'",("accepted" if accept else "queued",int(time.time()),ident))
        if cur.rowcount != 1:
            raise Conflict("task not awaiting review")

def inspect(conn, ident):
    row=conn.execute("SELECT id,title,capability,payload,status,worker,attempts,result FROM work WHERE id=?",(ident,)).fetchone()
    if row is None:
        raise ValueError("unknown task")
    out=dict(row)
    for field in ("payload","result"):
        if out[field] is not None:
            out[field]=json.loads(out[field])
    return out

def release(conn, ident, worker, token, now=None):
    now=int(time.time()) if now is None else now
    with conn:
        cur=conn.execute("UPDATE work SET status='queued',worker=NULL,lease_token=NULL,lease_until=NULL,updated=? WHERE id=? AND status='leased' AND worker=? AND lease_token=? AND lease_until>?",(now,ident,worker,token,now))
        if cur.rowcount!=1:
            raise Conflict("invalid or expired lease")
