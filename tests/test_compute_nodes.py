import sqlite3
import unittest
import compute_nodes as n
import workboard as w
import node_worker

class NodeTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:")
        self.c.row_factory=sqlite3.Row
        w.init(self.c)
        n.init(self.c)
    def tearDown(self):
        self.c.close()
    def test_identity_and_scope(self):
        a=n.issue(self.c,"GPU",["voxel.anatomy"])
        header="Bearer "+a["id"]+"."+a["token"]
        self.assertEqual(n.authenticate(self.c,header)["id"],a["id"])
        self.assertIsNone(n.authenticate(self.c,header+"x"))
        self.assertNotIn("token_hash",n.list_nodes(self.c)[0])
        w.enqueue(self.c,"private","llm.text",{})
        with self.assertRaises(w.Conflict):w.claim(self.c,"node-"+a["id"],"llm.text",node_id=a["id"])
        with self.assertRaises(ValueError):n.issue(self.c,"invalid",["shell"])
    def test_heartbeat(self):
        a=n.issue(self.c,"GPU",["voxel.anatomy"])
        data={"cpu_count":8,"ram_total_mib":32000,"ram_available_mib":16000,"gpus":[{"name":"test GPU","total_mib":4096,"used_mib":1024}]}
        n.heartbeat(self.c,a["id"],data,now=100)
        self.assertTrue(n.list_nodes(self.c,now=145)[0]["online"])
        self.assertFalse(n.list_nodes(self.c,now=146)[0]["online"])
        data["ram_available_mib"]=32001
        with self.assertRaises(ValueError):n.heartbeat(self.c,a["id"],data)
    def test_revoke_requeues_and_invalidates(self):
        a=n.issue(self.c,"GPU",["voxel.anatomy"])
        b=n.issue(self.c,"CPU",["voxel.anatomy"])
        i=w.enqueue(self.c,"one","voxel.anatomy",{})
        t=w.claim(self.c,"node-"+a["id"],"voxel.anatomy",node_id=a["id"])
        w.enqueue(self.c,"two","voxel.anatomy",{})
        self.assertIsNone(w.claim(self.c,"node-"+a["id"],"voxel.anatomy",node_id=a["id"]))
        with self.assertRaises(w.Conflict):w.submit(self.c,t["id"],"node-"+b["id"],t["lease_token"],{},node_id=b["id"])
        n.revoke(self.c,a["id"])
        self.assertEqual(w.inspect(self.c,t["id"])["status"],"queued")
        self.assertIsNone(n.authenticate(self.c,"Bearer "+a["id"]+"."+a["token"]))
        with self.assertRaises(w.Conflict):w.submit(self.c,t["id"],"node-"+a["id"],t["lease_token"],{},node_id=a["id"])
    def test_worker_roundtrip(self):
        a=n.issue(self.c,"worker",["voxel.anatomy"])
        i=w.enqueue(self.c,"demo","voxel.anatomy",{})
        worker="node-"+a["id"]
        def call(path,d):
            if path=="heartbeat":n.heartbeat(self.c,a["id"],d);return {}
            if path=="claim":return {"task":w.claim(self.c,worker,d["capability"],node_id=a["id"])}
            if path=="submit":w.submit(self.c,d["id"],worker,d["lease_token"],d["result"],node_id=a["id"]);return {}
            self.fail("unknown path")
        self.assertTrue(node_worker.cycle(call,lambda:{"cpu_count":1,"ram_total_mib":1024,"ram_available_mib":512,"gpus":[]}))
        self.assertEqual(w.inspect(self.c,i)["status"],"review")
        self.assertTrue(w.inspect(self.c,i)["result"]["synthetic"])
