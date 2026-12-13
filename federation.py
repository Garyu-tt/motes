"""R06 local federation: distinct agents, bounded shared conversation rounds.

Trusted local operator only. No network calls, shell execution or credentials.
"""
import argparse
import json
import re
import time
import uuid

SCHEMA = """
CREATE TABLE IF NOT EXISTS federation_agents(
 id TEXT PRIMARY KEY, provider TEXT NOT NULL, account TEXT NOT NULL,
 transport TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS federation_rounds(
 id TEXT PRIMARY KEY, created INTEGER NOT NULL, closed INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS federation_turns(
 round_id TEXT NOT NULL, position INTEGER NOT NULL, agent_id TEXT NOT NULL,
 PRIMARY KEY(round_id, position), UNIQUE(round_id, agent_id));
CREATE TABLE IF NOT EXISTS federation_messages(
 round_id TEXT NOT NULL, position INTEGER NOT NULL, author TEXT NOT NULL,
 body TEXT NOT NULL, created INTEGER NOT NULL, PRIMARY KEY(round_id, position));
"""
MAX_AGENTS = 8
MAX_TEXT = 8000
TRANSPORTS = {"manual", "api", "cli", "dot", "browser"}

def init(c):
    c.executescript(SCHEMA)

def ident(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", value):
        raise ValueError("invalid identifier")
    return value

def body(value):
    if not isinstance(value, str) or not value.strip() or len(value) > MAX_TEXT:
        raise ValueError("invalid message")
    return value

def register(c, agent, provider, account, transport):
    for value in (agent, provider, account):
        ident(value)
    if agent == "owner" or transport not in TRANSPORTS:
        raise ValueError("invalid agent or transport")
    with c:
        c.execute("INSERT INTO federation_agents VALUES(?,?,?,?)", (agent, provider, account, transport))

def start(c, prompt, agents):
    body(prompt)
    if not isinstance(agents, (list, tuple)) or not 1 <= len(agents) <= MAX_AGENTS:
        raise ValueError("invalid participant count")
    for agent in agents:
        ident(agent)
    if len(set(agents)) != len(agents):
        raise ValueError("duplicate participant")
    rid = uuid.uuid4().hex
    with c:
        c.execute("BEGIN IMMEDIATE")
        for agent in agents:
            if not c.execute("SELECT 1 FROM federation_agents WHERE id=?", (agent,)).fetchone():
                raise ValueError("unknown agent")
        c.execute("INSERT INTO federation_rounds(id,created) VALUES(?,?)", (rid, int(time.time())))
        c.execute("INSERT INTO federation_messages VALUES(?,0,'owner',?,?)", (rid, prompt, int(time.time())))
        c.executemany("INSERT INTO federation_turns VALUES(?,?,?)", [(rid, i, a) for i, a in enumerate(agents, 1)])
    return rid

def snapshot(c, rid):
    ident(rid)
    row = c.execute("SELECT closed FROM federation_rounds WHERE id=?", (rid,)).fetchone()
    if row is None:
        raise ValueError("unknown round")
    messages = [{"position": p, "author": a, "body": b} for p, a, b in c.execute(
        "SELECT position,author,body FROM federation_messages WHERE round_id=? ORDER BY position", (rid,))]
    turn = c.execute("""SELECT t.position,t.agent_id FROM federation_turns t
        WHERE t.round_id=? AND NOT EXISTS(SELECT 1 FROM federation_messages m
        WHERE m.round_id=t.round_id AND m.position=t.position) ORDER BY t.position LIMIT 1""", (rid,)).fetchone()
    return {"round_id": rid, "closed": bool(row[0]), "messages": messages,
            "next": None if row[0] or turn is None else {"position": turn[0], "agent": turn[1]}}

def submit(c, rid, agent, position, message):
    ident(agent)
    body(message)
    if type(position) is not int or not 1 <= position <= MAX_AGENTS:
        raise ValueError("invalid position")
    with c:
        c.execute("BEGIN IMMEDIATE")
        state = snapshot(c, rid)
        existing = next((m for m in state["messages"] if m["position"] == position), None)
        if existing:
            if existing["author"] == agent and existing["body"] == message:
                return False  # idempotent replay
            raise ValueError("conflicting replay")
        if state["next"] != {"position": position, "agent": agent}:
            raise ValueError("not the scheduled turn")
        c.execute("INSERT INTO federation_messages VALUES(?,?,?,?,?)", (rid, position, agent, message, int(time.time())))
        if snapshot(c, rid)["next"] is None:
            c.execute("UPDATE federation_rounds SET closed=1 WHERE id=?", (rid,))
    return True

def close(c, rid):
    ident(rid)
    with c:
        cur = c.execute("UPDATE federation_rounds SET closed=1 WHERE id=?", (rid,))
        if not cur.rowcount:
            raise ValueError("unknown round")

def main():
    import server
    import sys
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    reg = subs.add_parser("register")
    for name in ("agent", "provider", "account", "transport"):
        reg.add_argument(name)
    begin = subs.add_parser("start")
    begin.add_argument("agents", nargs="+")
    for action in ("show", "close", "reply"):
        sub = subs.add_parser(action)
        sub.add_argument("round_id")
        if action == "reply":
            sub.add_argument("agent")
            sub.add_argument("position", type=int)
    args = p.parse_args()
    server.init()
    c = server.connect()
    try:
        init(c)
        if args.action == "register":
            register(c, args.agent, args.provider, args.account, args.transport)
        elif args.action == "start":
            print(start(c, sys.stdin.read(MAX_TEXT + 1), args.agents))
        elif args.action == "show":
            print(json.dumps(snapshot(c, args.round_id), ensure_ascii=False, indent=2))
        elif args.action == "reply":
            print(json.dumps({"inserted": submit(c, args.round_id, args.agent, args.position, sys.stdin.read(MAX_TEXT + 1))}))
        else:
            close(c, args.round_id)
    finally:
        c.close()

if __name__ == "__main__":
    main()
