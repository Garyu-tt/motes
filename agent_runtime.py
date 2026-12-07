"""R04: persistent agent passports, bounded external calls, local scheduler."""
import time
import catalog
import workboard
import provider_client
import vault

SCHEMA = """
CREATE TABLE IF NOT EXISTS agent_runtime(
 slug TEXT PRIMARY KEY, model TEXT NOT NULL DEFAULT '', account TEXT,
 enabled INTEGER NOT NULL DEFAULT 0, daily_limit INTEGER NOT NULL DEFAULT 0,
 last_seen INTEGER, last_status TEXT NOT NULL DEFAULT 'disabled');
CREATE TABLE IF NOT EXISTS agent_usage(
 slug TEXT NOT NULL, day INTEGER NOT NULL, calls INTEGER NOT NULL,
 PRIMARY KEY(slug,day));
"""

def init(c):
    c.executescript(SCHEMA)
    with c:
        for slug,_ in catalog.PROVIDERS:
            c.execute("INSERT OR IGNORE INTO agent_runtime(slug) VALUES(?)",(slug,))

def configure(c, slug, model, account, enabled, daily_limit):
    if slug not in dict(catalog.PROVIDERS):
        raise ValueError("unknown agent")
    if type(enabled) is not bool or type(daily_limit) is not int or not 0<=daily_limit<=1000:
        raise ValueError("invalid enable or daily limit")
    if not isinstance(model,str) or len(model)>200 or (account is not None and (not isinstance(account,str) or len(account)>120)):
        raise ValueError("invalid model/account")
    if enabled:
        if not model.strip() or not daily_limit or not vault.configured(c,"provider-"+slug):
            raise ValueError("model, credential and positive call budget required")
        provider_client.endpoint(slug,account)
    with c:
        c.execute("UPDATE agent_runtime SET model=?,account=?,enabled=?,daily_limit=?,last_status=? WHERE slug=?",
                  (model.strip(),account,int(enabled),daily_limit,"ready" if enabled else "disabled",slug))

def passports(c, now=None):
    day=(int(time.time()) if now is None else now)//86400
    return [dict(row) for row in c.execute("""SELECT a.slug,a.model,a.account,a.enabled,a.daily_limit,a.last_seen,a.last_status,
           COALESCE(u.calls,0) AS calls_today FROM agent_runtime a LEFT JOIN agent_usage u ON a.slug=u.slug AND u.day=? ORDER BY a.slug""",(day,))]

def reserve_call(c, slug, now=None):
    now=int(time.time()) if now is None else now
    with c:
        c.execute("BEGIN IMMEDIATE")
        a=c.execute("SELECT * FROM agent_runtime WHERE slug=?",(slug,)).fetchone()
        if a is None or not a["enabled"]:
            return None
        row=c.execute("SELECT calls FROM agent_usage WHERE slug=? AND day=?",(slug,now//86400)).fetchone()
        if (row[0] if row else 0)>=a["daily_limit"]:
            c.execute("UPDATE agent_runtime SET last_seen=?,last_status='budget exhausted' WHERE slug=?",(now,slug))
            return None
        c.execute("INSERT INTO agent_usage VALUES(?,?,1) ON CONFLICT(slug,day) DO UPDATE SET calls=calls+1",(slug,now//86400))
        return dict(a)

def heartbeat(c, slug, status):
    with c:
        c.execute("UPDATE agent_runtime SET last_seen=?,last_status=? WHERE slug=?",(int(time.time()),status,slug))

def tick(c, slug, infer=provider_client.chat):
    a=c.execute("SELECT * FROM agent_runtime WHERE slug=?",(slug,)).fetchone()
    if a is None or not a["enabled"]:
        return None
    if not vault.configured(c,"provider-"+slug):
        heartbeat(c,slug,"credential missing")
        return None
    worker="agent-"+slug
    task=workboard.claim(c,worker,"llm.text",seconds=120)
    if task is None:
        heartbeat(c,slug,"idle")
        return None
    payload=task["payload"]
    prompt=payload.get("prompt")
    if set(payload)!={"prompt","external_allowed"} or payload.get("external_allowed") is not True or not isinstance(prompt,str) or not 1<=len(prompt)<=8000:
        result={"ok":False,"error":"invalid or unauthorized external prompt"}
    else:
        reservation=reserve_call(c,slug)
        if reservation is None:
            workboard.release(c,task["id"],worker,task["lease_token"])
            return None
        try:
            answer=infer(c,slug,reservation["model"],prompt,reservation["account"])
            result={"ok":True,"text":answer[:1000],"provider":slug,"model":reservation["model"],"truncated":len(answer)>1000}
        except Exception:
            # Never store raw exceptions: upstream text may include credentials.
            result={"ok":False,"error":"provider call failed","provider":slug}
    workboard.submit(c,task["id"],worker,task["lease_token"],result)
    heartbeat(c,slug,"review" if result["ok"] else "error")
    return task["id"]
