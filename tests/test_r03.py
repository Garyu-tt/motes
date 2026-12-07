import io
import json
import sqlite3
import unittest
from unittest.mock import patch
import catalog
import provider_client as p
import slack_bridge as s

class R03Tests(unittest.TestCase):
    def test_seed(self):
        with sqlite3.connect(":memory:") as c:
            c.execute("CREATE TABLE records(id TEXT PRIMARY KEY,kind TEXT,name TEXT,detail TEXT,created INTEGER)")
            catalog.seed(c)
            c.execute("UPDATE records SET detail='owner change' WHERE id='provider-gemini'")
            catalog.seed(c)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM records WHERE kind='providers'").fetchone()[0],17)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM records WHERE kind='agents'").fetchone()[0],17)
            self.assertEqual(c.execute("SELECT detail FROM records WHERE id='provider-gemini'").fetchone()[0],"owner change")
    def test_provider_transport(self):
        def send(req,timeout):
            self.assertEqual(req.full_url,"https://openrouter.ai/api/v1/chat/completions")
            self.assertEqual(req.get_header("Authorization"),"Bearer test-key")
            self.assertEqual(json.loads(req.data)["max_tokens"],128)
            return io.BytesIO(b'{"choices":[{"message":{"content":"OK"}}]}')
        with patch.object(p.vault,"get",return_value="test-key"):
            self.assertEqual(p.chat(None,"openrouter","model","ping",transport=send),"OK")
            with self.assertRaises(ValueError):p.chat(None,"kiwi","m","hi",transport=send)
        self.assertEqual(len(p.ENDPOINTS),15)
        self.assertEqual(p.endpoint("kiwi","llm.kiwi"),"https://api.llm.kiwi/v1")
        self.assertIn("a"*32,p.endpoint("cloudflare","a"*32))
        with self.assertRaises(ValueError):p.endpoint("cloudflare","bad/path")
    def test_slack_transport(self):
        def send(req,timeout):
            self.assertEqual(req.full_url,"https://slack.com/api/chat.postMessage")
            self.assertEqual(json.loads(req.data)["channel"],"C123456789")
            return io.BytesIO(b'{"ok":true,"channel":"C123456789","ts":"1.2"}')
        self.assertEqual(s.publish("xoxb-test","C123456789","hello",transport=send)["ts"],"1.2")
        with self.assertRaises(ValueError):s.publish("bad","C123456789","hello",transport=send)
