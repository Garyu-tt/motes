import sqlite3
import unittest
from unittest.mock import patch
import agent_runtime as a
import workboard as w
import events
import runtime

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:")
        self.c.row_factory=sqlite3.Row
        w.init(self.c)
        a.init(self.c)
        events.init(self.c)
    def tearDown(self):
        self.c.close()
    def configure(self, limit=2):
        with patch.object(a.vault,"configured",return_value=True):
            a.configure(self.c,"openrouter","test-model",None,True,limit)
    def test_disabled_default_and_budget(self):
        self.assertEqual(len(a.passports(self.c)),17)
        self.assertTrue(all(not p["enabled"] for p in a.passports(self.c)))
        self.configure(1)
        self.assertIsNotNone(a.reserve_call(self.c,"openrouter",now=100))
        self.assertIsNone(a.reserve_call(self.c,"openrouter",now=101))
        self.assertIsNotNone(a.reserve_call(self.c,"openrouter",now=86401))
    def test_task_to_review(self):
        self.configure()
        i=w.enqueue(self.c,"test","llm.text",{"prompt":"test","external_allowed":True})
        with patch.object(a.vault,"configured",return_value=True):
            self.assertEqual(a.tick(self.c,"openrouter",infer=lambda *x:"answer"),i)
        self.assertEqual(w.inspect(self.c,i)["result"]["text"],"answer")
        w.review(self.c,i,True)
        self.assertEqual([x[0] for x in self.c.execute("SELECT status FROM slack_outbox ORDER BY id")],["review","accepted"])
    def test_no_external_consent(self):
        self.configure()
        i=w.enqueue(self.c,"test","llm.text",{"prompt":"private"})
        with patch.object(a.vault,"configured",return_value=True):
            a.tick(self.c,"openrouter",infer=lambda *x:self.fail("must not call"))
        self.assertFalse(w.inspect(self.c,i)["result"]["ok"])
    def test_slack_uncertain_no_retry(self):
        self.configure()
        i=w.enqueue(self.c,"private title","llm.text",{"prompt":"private"})
        with patch.object(a.vault,"configured",return_value=True):
            a.tick(self.c,"openrouter",infer=lambda *x:self.fail("must not call"))
        def send(token,channel,message):
            self.assertNotIn("private",message)
            raise RuntimeError("timeout")
        with patch.dict("os.environ",{"MOTES_SLACK_BOT_TOKEN":"xoxb-test","MOTES_SLACK_CHANNEL":"C123456789"}):
            self.assertIsNotNone(events.dispatch_once(self.c,send=send))
            self.assertIsNone(events.dispatch_once(self.c,send=send))
        self.assertEqual(self.c.execute("SELECT state FROM slack_outbox").fetchone()[0],"uncertain")
    def test_local_cycle(self):
        i=w.enqueue(self.c,"voxel","voxel.anatomy",{})
        self.assertEqual(runtime.cycle(self.c),{"voxel":1,"agents":0,"slack":0})
        self.assertEqual(w.inspect(self.c,i)["status"],"review")
