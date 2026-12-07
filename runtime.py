"""Trusted single-host colony runtime. Explicit opt-in for external services."""
import argparse
import time
import socket
import fcntl
import agent_runtime
import events
import voxel_worker

def cycle(c, external=False, slack=False):
    counts={"voxel":0,"agents":0,"slack":0}
    if voxel_worker.run_once(c,socket.gethostname()+"-voxel"):
        counts["voxel"]+=1
    if external:
        # Least recently served agent goes first, to avoid fixed-order starvation.
        for a in sorted(agent_runtime.passports(c),key=lambda x:(x["last_seen"] or 0,x["slug"])):
            if a["enabled"] and a["calls_today"]<a["daily_limit"]:
                try:
                    if agent_runtime.tick(c,a["slug"]):
                        counts["agents"]+=1
                except Exception:
                    agent_runtime.heartbeat(c,a["slug"],"runtime error")
    if slack and events.dispatch_once(c):
        counts["slack"]+=1
    return counts

def main():
    import server
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-external",action="store_true")
    parser.add_argument("--allow-slack",action="store_true")
    parser.add_argument("--once",action="store_true")
    args=parser.parse_args()
    server.init()
    with (server.DATA/"runtime.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        while True:
            c=server.connect()
            try:
                cycle(c,args.allow_external,args.allow_slack)
            finally:
                c.close()
            if args.once: break
            time.sleep(5)

if __name__=="__main__":
    main()
