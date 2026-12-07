"""Persistent, opt-in Slack status delivery. Never publishes task prompts/results."""
import time
import os
import slack_bridge

SCHEMA = """
CREATE TABLE IF NOT EXISTS slack_outbox(
 id INTEGER PRIMARY KEY, task_id TEXT NOT NULL, status TEXT NOT NULL,
 state TEXT NOT NULL DEFAULT 'pending', created INTEGER NOT NULL, receipt TEXT);
CREATE TRIGGER IF NOT EXISTS slack_work_status AFTER UPDATE OF status ON work
WHEN NEW.status != OLD.status AND NEW.status IN ('review','accepted')
BEGIN
 INSERT INTO slack_outbox(task_id,status,created) VALUES(NEW.id,NEW.status,NEW.updated);
END;
"""

def init(c):
    c.executescript(SCHEMA)

def dispatch_once(c, send=slack_bridge.publish):
    token=os.environ.get("MOTES_SLACK_BOT_TOKEN")
    channel=os.environ.get("MOTES_SLACK_CHANNEL")
    if not token or not channel:
        return None
    with c:
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT id,task_id,status FROM slack_outbox WHERE state='pending' ORDER BY id LIMIT 1").fetchone()
        if row is None:
            return None
        c.execute("UPDATE slack_outbox SET state='sending' WHERE id=?",(row["id"],))
    try:
        receipt=send(token,channel,"MOTES task "+row["task_id"]+" → "+row["status"]+" · event "+str(row["id"]))
    except Exception:
        # Delivery may have succeeded despite a timeout. Never auto-repeat.
        with c:
            c.execute("UPDATE slack_outbox SET state='uncertain' WHERE id=?",(row["id"],))
        return row["id"]
    with c:
        c.execute("UPDATE slack_outbox SET state='sent',receipt=? WHERE id=?",(str(receipt["ts"]),row["id"]))
    return row["id"]
