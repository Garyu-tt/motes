"""Local-only MOTES R01 bootstrap. See LICENSE."""
import hashlib, hmac, json, os, secrets, sqlite3, time, threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
import workboard
import vault
import catalog
import agent_runtime
import events
import compute_nodes

DATA = Path(os.environ.get("MOTES_DATA", "state"))
DB = DATA / "motes.sqlite"
KINDS = {"agents", "providers", "nodes", "tasks", "pipelines", "integrations"}
SESSIONS = {}
LOCK = threading.Lock()
UI = Path(__file__).with_name("index.html")

def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600000).hex()

def connect():
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    return c

def init():
    os.umask(0o077)
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    if DATA.is_symlink() or DATA.stat().st_mode & 0o077:
        raise RuntimeError("MOTES_DATA must be a private directory")
    if DB.exists() and (DB.is_symlink() or DB.stat().st_mode & 0o077):
        raise RuntimeError("Database must be private")
    with connect() as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS admin(id INTEGER PRIMARY KEY CHECK(id=1), salt TEXT, hash TEXT, rotate INTEGER);
        CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, kind TEXT, name TEXT, detail TEXT, created INTEGER);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, action TEXT, created INTEGER);""")
        workboard.init(c)
        vault.init(c)
        catalog.seed(c)
        agent_runtime.init(c)
        events.init(c)
        compute_nodes.init(c)
        if not c.execute("SELECT 1 FROM admin").fetchone():
            salt = secrets.token_hex(16)
            c.execute("INSERT INTO admin VALUES(1,?,?,1)", (salt, digest("admin",salt)))

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def reply(self, status, data, cookie=None, mime="application/json"):
        body = json.dumps(data, ensure_ascii=False).encode() if mime=="application/json" else data
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length",str(len(body)))
        if cookie: self.send_header("Set-Cookie",cookie)
        self.end_headers()
        self.wfile.write(body)
    def session(self):
        try:
            c=SimpleCookie(self.headers.get("Cookie",""))
            token=c["motes"].value
        except (KeyError,ValueError): return None
        with LOCK:
            exp=SESSIONS.get(token,0)
            return token if exp>time.time() else None
    def body(self):
        if self.headers.get("Content-Type")!="application/json": raise ValueError()
        n=int(self.headers.get("Content-Length","0"))
        if not 0<n<=16384: raise ValueError()
        d=json.loads(self.rfile.read(n))
        if not isinstance(d,dict): raise ValueError()
        return d
    def allowed_host(self):
        return self.headers.get("Host") in {"127.0.0.1:8765","localhost:8765"}
    def do_GET(self):
        if not self.allowed_host(): return self.reply(403,{"error":"local host only"})
        if self.path=="/": return self.reply(200,UI.read_bytes(),mime="text/html; charset=utf-8")
        if self.path=="/health": return self.reply(200,{"status":"ok","runtime":"local-workboard"})
        if not self.session(): return self.reply(401,{"error":"login required"})
        with connect() as c:
            rotate=c.execute("SELECT rotate FROM admin").fetchone()[0]
            if self.path=="/api/session": return self.reply(200,{"rotate":bool(rotate)})
            if rotate: return self.reply(403,{"error":"change password first"})
            if self.path=="/api/state":
                records=[dict(x) for x in c.execute("SELECT * FROM records ORDER BY created DESC")]
                for record in records:
                    if record["kind"]=="providers": record["credential_configured"]=vault.configured(c,record["id"])
                audit=[dict(x) for x in c.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 100")]
                return self.reply(200,{"records":records,"audit":audit,"work":workboard.list_work(c),"agents":agent_runtime.passports(c),"compute_nodes":compute_nodes.list_nodes(c),"events":[dict(x) for x in c.execute("SELECT id,task_id,status,state,created FROM slack_outbox ORDER BY id DESC LIMIT 100")]})
            if self.path.startswith("/api/work/"):
                try: return self.reply(200,workboard.inspect(c,self.path.rsplit("/",1)[1]))
                except ValueError: return self.reply(404,{"error":"unknown task"})
        return self.reply(404,{"error":"not found"})
    def node_post(self):
        if not self.allowed_host() or self.headers.get("Origin"):
            return self.reply(403,{"error":"node API requires local tunnel and no browser origin"})
        try: d=self.body()
        except (ValueError,TypeError): return self.reply(400,{"error":"invalid request"})
        with connect() as c:
            node=compute_nodes.authenticate(c,self.headers.get("Authorization"))
            if node is None: return self.reply(401,{"error":"node authorization required"})
            ident=node["id"]
            worker="node-"+ident
            try:
                if self.path=="/api/node/heartbeat":
                    compute_nodes.heartbeat(c,ident,d)
                    return self.reply(200,{})
                if self.path=="/api/node/claim":
                    return self.reply(200,{"task":workboard.claim(c,worker,d.get("capability"),seconds=120,node_id=ident)})
                if self.path=="/api/node/submit":
                    workboard.submit(c,d.get("id"),worker,d.get("lease_token"),d.get("result"),node_id=ident)
                    return self.reply(200,{})
            except workboard.Conflict: return self.reply(409,{"error":"invalid lease or scope"})
            except (ValueError,TypeError): return self.reply(400,{"error":"invalid node request"})
        return self.reply(404,{"error":"unknown node action"})
    def do_POST(self):
        if self.path.startswith("/api/node/"): return self.node_post()
        if not self.allowed_host() or self.headers.get("Origin") not in {"http://127.0.0.1:8765","http://localhost:8765"}:
            return self.reply(403,{"error":"local origin required"})
        try: d=self.body()
        except (ValueError,TypeError): return self.reply(400,{"error":"invalid request"})
        with connect() as c:
            a=c.execute("SELECT * FROM admin").fetchone()
            if self.path=="/api/login":
                p=d.get("password")
                if d.get("username")!="admin" or not isinstance(p,str) or len(p)>512 or not hmac.compare_digest(a["hash"],digest(p,a["salt"])):
                    return self.reply(401,{"error":"invalid login"})
                t=secrets.token_urlsafe(32)
                with LOCK:
                    SESSIONS.clear()
                    SESSIONS[t]=time.time()+3600
                return self.reply(200,{"rotate":bool(a["rotate"])},f"motes={t}; Path=/; HttpOnly; SameSite=Strict; Max-Age=3600")
            if not self.session(): return self.reply(401,{"error":"login required"})
            if self.path=="/api/logout":
                with LOCK: SESSIONS.clear()
                return self.reply(200,{}, "motes=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict")
            if self.path=="/api/password":
                p=d.get("password")
                if not isinstance(p,str) or not 12<=len(p)<=512 or p=="admin": return self.reply(400,{"error":"12–512 characters required"})
                salt=secrets.token_hex(16)
                c.execute("UPDATE admin SET salt=?,hash=?,rotate=0 WHERE id=1",(salt,digest(p,salt)))
                c.execute("INSERT INTO audit(action,created) VALUES(?,?)",("password changed",int(time.time())))
                c.commit()
                with LOCK: SESSIONS.clear()
                return self.reply(200,{"login_again":True},"motes=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict")
            if a["rotate"]: return self.reply(403,{"error":"change password first"})
            if self.path=="/api/nodes/issue":
                try: return self.reply(201,compute_nodes.issue(c,d.get("name"),d.get("capabilities")))
                except (ValueError,TypeError): return self.reply(400,{"error":"invalid node configuration"})
            if self.path=="/api/nodes/revoke":
                if not isinstance(d.get("id"),str): return self.reply(400,{"error":"invalid node"})
                compute_nodes.revoke(c,d["id"])
                return self.reply(200,{})
            if self.path=="/api/agent/configure":
                try:
                    agent_runtime.configure(c,d.get("slug"),d.get("model"),d.get("account"),d.get("enabled"),d.get("daily_limit"))
                except (ValueError,TypeError): return self.reply(400,{"error":"invalid configuration; check credential, model, account and limit"})
                return self.reply(200,{})
            if self.path=="/api/provider/credential":
                ident=d.get("id")
                if not isinstance(ident,str) or not c.execute("SELECT 1 FROM records WHERE id=? AND kind='providers'",(ident,)).fetchone():
                    return self.reply(404,{"error":"unknown provider"})
                try:
                    if d.get("remove") is True: vault.remove(c,ident)
                    else: vault.put(c,ident,d.get("secret"))
                except ValueError: return self.reply(400,{"error":"invalid credential"})
                except (OSError,RuntimeError): return self.reply(503,{"error":"vault unavailable"})
                return self.reply(200,{"configured":vault.configured(c,ident)})
            if self.path.startswith("/api/work/"):
                try:
                    action=self.path.rsplit("/",1)[1]
                    if action=="enqueue":
                        return self.reply(201,{"id":workboard.enqueue(c,d.get("title"),d.get("capability"),d.get("payload",{}))})
                    if action=="claim":
                        return self.reply(200,{"task":workboard.claim(c,d.get("worker"),d.get("capability"),d.get("seconds",120))})
                    if action=="submit":
                        workboard.submit(c,d.get("id"),d.get("worker"),d.get("lease_token"),d.get("result")); return self.reply(200,{})
                    if action=="review":
                        workboard.review(c,d.get("id"),d.get("accept")); return self.reply(200,{})
                except workboard.Conflict as e: return self.reply(409,{"error":str(e)})
                except (ValueError,TypeError) as e: return self.reply(400,{"error":str(e)})
                return self.reply(404,{"error":"unknown action"})
            if self.path=="/api/records":
                k,n,v=d.get("kind"),d.get("name"),d.get("detail","")
                if not isinstance(k,str) or k not in KINDS or not isinstance(n,str) or not 1<=len(n.strip())<=120 or not isinstance(v,str) or len(v)>2000:
                    return self.reply(400,{"error":"invalid record"})
                if set(d)-{"kind","name","detail"}: return self.reply(400,{"error":"unsupported fields; no secrets"})
                ident=secrets.token_hex(12)
                c.execute("INSERT INTO records VALUES(?,?,?,?,?)",(ident,k,n.strip(),v,int(time.time())))
                c.execute("INSERT INTO audit(action,created) VALUES(?,?)",("created "+k+" "+ident,int(time.time())))
                c.commit()
                return self.reply(201,{"id":ident})
        return self.reply(404,{"error":"not found"})

if __name__=="__main__":
    init()
    ThreadingHTTPServer(("127.0.0.1",8765), Handler).serve_forever()
