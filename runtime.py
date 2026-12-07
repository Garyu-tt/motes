"""Trusted single-host colony runtime. Explicit opt-in for external services."""
import argparse
import time
import socket
import fcntl
from concurrent.futures import ThreadPoolExecutor
import agent_runtime
import events
import voxel_worker

def cycle(c, external=False, slack=False, parallel=1, connect=None):
    counts={"voxel":0,"agents":0,"slack":0}
    if voxel_worker.run_once(c,socket.gethostname()+"-voxel"):
        counts["voxel"]+=1
    if external:
        # Least recently served agent goes first, to avoid fixed-order starvation.
        candidates=[a["slug"] for a in sorted(agent_runtime.passports(c),key=lambda x:(x["last_seen"] or 0,x["slug"])) if a["enabled"] and a["calls_today"]<a["daily_limit"]]
        def run(db,slug):
            try:
                return bool(agent_runtime.tick(db,slug))
            except Exception:
                agent_runtime.heartbeat(db,slug,"runtime error")
                return False
        if parallel>1 and connect is not None:
            def isolated(slug):
                db=connect()
                try: return run(db,slug)
                finally: db.close()
            with ThreadPoolExecutor(max_workers=parallel) as pool:
                counts["agents"]+=sum(pool.map(isolated,candidates))
        else:
            counts["agents"]+=sum(run(c,slug) for slug in candidates)
    if slack and events.dispatch_once(c):
        counts["slack"]+=1
    return counts

def main():
    import server
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-external",action="store_true")
    parser.add_argument("--allow-slack",action="store_true")
    parser.add_argument("--once",action="store_true")
    parser.add_argument("--parallel",type=int,choices=range(1,9),default=1)
    args=parser.parse_args()
    server.init()
    with (server.DATA/"runtime.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        while True:
            c=server.connect()
            try:
                cycle(c,args.allow_external,args.allow_slack,args.parallel,server.connect)
            finally:
                c.close()
            if args.once: break
            time.sleep(5)

if __name__=="__main__":
    main()
