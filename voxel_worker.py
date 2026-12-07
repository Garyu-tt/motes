"""Trusted local demonstration worker. No network calls or shell execution."""
import argparse
import json
import socket
import workboard
from plugins.voxel_anatomy import demo

CAPABILITY = "voxel.anatomy"

def execute(payload):
    if payload != {} and payload != {"preset":"synthetic-demo"}:
        raise ValueError("only synthetic-demo preset is implemented")
    volume, nerve = demo()
    return {"synthetic":True,"shape":list(volume.shape),
            "cells":[[list(p),t] for p,t in sorted(volume.cells.items())],
            "nerve":[list(p) for p in nerve]}

def run_once(conn, worker):
    task = workboard.claim(conn,worker,CAPABILITY)
    if task is None:
        return None
    try:
        result = execute(task["payload"])
    except ValueError as exc:
        result = {"ok":False,"error":str(exc)}
    workboard.submit(conn,task["id"],worker,task["lease_token"],result)
    return task["id"]

def main():
    import server
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker",default=socket.gethostname()+"-voxel")
    args=parser.parse_args()
    server.init()
    conn=server.connect()
    try:
        ident=run_once(conn,args.worker)
        print(json.dumps({"submitted":ident}))
    finally:
        conn.close()

if __name__=="__main__":
    main()
