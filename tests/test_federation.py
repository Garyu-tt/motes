import sqlite3
import tempfile
import unittest
import federation as f

class FederationTest(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        f.init(self.c)
        f.register(self.c, "gpt1", "openai", "account1", "cli")
        f.register(self.c, "gpt2", "openai", "account2", "cli")
        f.register(self.c, "claude", "anthropic", "free", "manual")
        f.register(self.c, "gemini", "google", "paid", "manual")

    def tearDown(self):
        self.c.close()

    def test_ordered_group(self):
        rid = f.start(self.c, "task", ["gpt1", "claude", "gemini", "gpt2"])
        for i, a in enumerate(["gpt1", "claude", "gemini", "gpt2"], 1):
            self.assertEqual(f.snapshot(self.c, rid)["next"], {"position": i, "agent": a})
            self.assertTrue(f.submit(self.c, rid, a, i, "answer " + a))
        state = f.snapshot(self.c, rid)
        self.assertTrue(state["closed"])
        self.assertEqual(len(state["messages"]), 5)
        self.assertIsNone(state["next"])

    def test_order_and_replay(self):
        rid = f.start(self.c, "task", ["gpt1", "gpt2"])
        with self.assertRaises(ValueError):
            f.submit(self.c, rid, "gpt2", 2, "early")
        self.assertTrue(f.submit(self.c, rid, "gpt1", 1, "answer"))
        self.assertFalse(f.submit(self.c, rid, "gpt1", 1, "answer"))
        with self.assertRaises(ValueError):
            f.submit(self.c, rid, "gpt1", 1, "changed")
        self.assertEqual(len(f.snapshot(self.c, rid)["messages"]), 2)

    def test_limits_and_close(self):
        for agents in ([], ["gpt1", "gpt1"], ["unknown"], ["gpt1"] * 9):
            with self.assertRaises(ValueError):
                f.start(self.c, "task", agents)
        with self.assertRaises(ValueError):
            f.start(self.c, "x" * 8001, ["gpt1"])
        rid = f.start(self.c, "task", ["gpt1"])
        f.close(self.c, rid)
        with self.assertRaises(ValueError):
            f.submit(self.c, rid, "gpt1", 1, "late")

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = tmp + "/db"
            a = sqlite3.connect(path)
            f.init(a)
            f.register(a, "one", "openai", "a", "manual")
            rid = f.start(a, "task", ["one"])
            a.close()
            b = sqlite3.connect(path)
            try:
                f.init(b)
                self.assertEqual(f.snapshot(b, rid)["next"]["agent"], "one")
                f.submit(b, rid, "one", 1, "done")
                self.assertTrue(f.snapshot(b, rid)["closed"])
            finally:
                b.close()
