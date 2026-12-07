import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
import workboard as w

class WorkboardTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"work.sqlite"
        self.c=self.connect()
        w.init(self.c)
    def connect(self):
        c=sqlite3.connect(self.path,timeout=5)
        c.row_factory=sqlite3.Row
        return c
    def tearDown(self):
        self.c.close()
        self.tmp.cleanup()
    def test_lifecycle(self):
        i=w.enqueue(self.c,"Fly","voxel",{"resolution":32})
        self.assertIsNone(w.claim(self.c,"a","llm"))
        t=w.claim(self.c,"a","voxel",now=100)
        self.assertEqual(t["id"],i)
        self.assertEqual(t["payload"],{"resolution":32})
        with self.assertRaises(w.Conflict):
            w.submit(self.c,i,"b",t["lease_token"],{},now=101)
        w.submit(self.c,i,"a",t["lease_token"],{"artifact":"fly.vox"},now=101)
        self.assertEqual(w.inspect(self.c,i)["status"],"review")
        w.review(self.c,i,True)
        self.assertEqual(w.inspect(self.c,i)["status"],"accepted")
        with self.assertRaises(w.Conflict): w.review(self.c,i,False)
    def test_expiry_and_rejection(self):
        i=w.enqueue(self.c,"Fly","voxel",{})
        a=w.claim(self.c,"a","voxel",seconds=10,now=100)
        b=w.claim(self.c,"b","voxel",now=110)
        with self.assertRaises(w.Conflict): w.submit(self.c,i,"a",a["lease_token"],{},now=111)
        w.submit(self.c,i,"b",b["lease_token"],{},now=111)
        w.review(self.c,i,False)
        self.assertEqual(w.inspect(self.c,i)["attempts"],2)
        self.assertEqual(w.claim(self.c,"c","voxel",now=112)["id"],i)
    def test_concurrent_claim(self):
        w.enqueue(self.c,"Fly","voxel",{})
        out=[]
        barrier=threading.Barrier(2)
        def worker(name):
            c=self.connect()
            try:
                barrier.wait()
                out.append(w.claim(c,name,"voxel",now=100))
            finally: c.close()
        ts=[threading.Thread(target=worker,args=(str(i),)) for i in range(2)]
        for t in ts:t.start()
        for t in ts:t.join()
        self.assertEqual(len(out),2)
        self.assertEqual(sum(x is not None for x in out),1)
        self.assertNotIn("lease_token",w.list_work(self.c)[0])
    def test_bad_data(self):
        for payload in ([],{"x":"x"*9000},{"x":float("nan")}):
            with self.assertRaises(ValueError):w.enqueue(self.c,"a","b",payload)
        with self.assertRaises(ValueError):w.claim(self.c,"a","b",seconds=True)
