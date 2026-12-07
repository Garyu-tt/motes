import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
import agent_runtime
import workboard
import runtime

class ParallelTests(unittest.TestCase):
    def test_two_agents_two_jobs(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db"
            def connect():
                db=sqlite3.connect(path,timeout=10)
                db.row_factory=sqlite3.Row
                return db
            c=connect()
            try:
                workboard.init(c)
                agent_runtime.init(c)
                with patch.object(agent_runtime.vault,"configured",return_value=True):
                    for slug in ("openrouter","mistral"):
                        agent_runtime.configure(c,slug,"test",None,True,1)
                    ids=[workboard.enqueue(c,"job","llm.text",{"prompt":"test","external_allowed":True}) for _ in range(2)]
                    barrier=threading.Barrier(2)
                    def infer(*args):
                        barrier.wait(timeout=5)
                        return "parallel"
                    original=agent_runtime.tick
                    with patch.object(agent_runtime,"tick",side_effect=lambda db,slug:original(db,slug,infer=infer)):
                        result=runtime.cycle(c,external=True,parallel=2,connect=connect)
                self.assertEqual(result["agents"],2)
                for ident in ids:
                    self.assertEqual(workboard.inspect(c,ident)["result"]["text"],"parallel")
            finally:c.close()
