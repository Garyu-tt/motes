import sqlite3
import unittest
import workboard
import voxel_worker

class WorkerTests(unittest.TestCase):
    def test_full_pipeline(self):
        with sqlite3.connect(":memory:") as c:
            c.row_factory=sqlite3.Row
            workboard.init(c)
            ident=workboard.enqueue(c,"Synthetic fly anatomy",voxel_worker.CAPABILITY,{})
            self.assertEqual(voxel_worker.run_once(c,"local"),ident)
            task=workboard.inspect(c,ident)
            self.assertEqual(task["status"],"review")
            result=task["result"]
            self.assertTrue(result["synthetic"])
            self.assertTrue(result["nerve"])
            points=[tuple(x[0]) for x in result["cells"]]
            self.assertEqual(len(points),len(set(points)))
            workboard.review(c,ident,True)
            self.assertIsNone(voxel_worker.run_once(c,"local"))
    def test_unsupported_preset(self):
        with self.assertRaises(ValueError):
            voxel_worker.execute({"preset":"real-fly"})
