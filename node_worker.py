"""Linux node worker, connected through an operator-managed SSH tunnel."""
import argparse
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path
import voxel_worker
from provider_client import NoRedirect

def telemetry():
    mem={}
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith(("MemTotal:","MemAvailable:")):
            k,v=line.split(":",1)
            mem[k]=int(v.split()[0])//1024
    gpus=[]
    try:
        out=subprocess.run(["nvidia-smi","--query-gpu=name,memory.total,memory.used","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=5,check=True)
        for line in out.stdout.splitlines():
            name,total,used=line.rsplit(",",2)
            gpus.append({"name":name.strip(),"total_mib":int(total),"used_mib":int(used)})
    except (OSError,subprocess.SubprocessError,ValueError):
        gpus=[]
    return {"cpu_count":os.cpu_count() or 1,"ram_total_mib":mem["MemTotal"],"ram_available_mib":mem["MemAvailable"],"gpus":gpus}

def rpc(path,data,credential,port=8765):
    req=urllib.request.Request("http://127.0.0.1:"+str(port)+"/api/node/"+path,
        data=json.dumps(data).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+credential,"Host":"127.0.0.1:8765"},method="POST")
    with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=10) as res:
        body=res.read(65537)
    if len(body)>65536: raise RuntimeError("response too large")
    return json.loads(body)

def cycle(call, measure=telemetry):
    call("heartbeat",measure())
    task=call("claim",{"capability":"voxel.anatomy"})["task"]
    if task is None: return False
    try:
        result=voxel_worker.execute(task["payload"])
    except ValueError:
        result={"ok":False,"error":"unsupported voxel payload"}
    call("submit",{"id":task["id"],"lease_token":task["lease_token"],"result":result})
    return True

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--once",action="store_true")
    args=p.parse_args()
    credential=os.environ.get("MOTES_NODE_CREDENTIAL")
    if not credential: p.error("MOTES_NODE_CREDENTIAL required")
    if not 1<=args.port<=65535: p.error("invalid port")
    while True:
        try: cycle(lambda path,data:rpc(path,data,credential,args.port))
        except (OSError,ValueError,KeyError,RuntimeError):
            if args.once: raise SystemExit("node connection or task failed") from None
        if args.once: break
        time.sleep(5)

if __name__=="__main__":
    main()
