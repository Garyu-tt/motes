import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import urllib.error
import server
import compute_nodes
import workboard
import node_worker

class NodeHTTPTests(unittest.TestCase):
    def test_real_http_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            data=Path(d)/"state"
            with patch.object(server,"DATA",data),patch.object(server,"DB",data/"db.sqlite"):
                server.init()
                c=server.connect()
                try:
                    a=compute_nodes.issue(c,"test",["voxel.anatomy"])
                    ident=workboard.enqueue(c,"demo","voxel.anatomy",{})
                    http=ThreadingHTTPServer(("127.0.0.1",0),server.Handler)
                    t=threading.Thread(target=http.serve_forever,daemon=True)
                    t.start()
                    try:
                        port=http.server_address[1]
                        key=a["id"]+"."+a["token"]
                        def rpc(path,payload):return node_worker.rpc(path,payload,key,port)
                        self.assertTrue(node_worker.cycle(rpc,lambda:{"cpu_count":2,"ram_total_mib":4096,"ram_available_mib":2048,"gpus":[]}))
                        self.assertEqual(workboard.inspect(c,ident)["status"],"review")
                        with self.assertRaises(urllib.error.HTTPError) as err:
                            rpc("claim",{"capability":"llm.text"})
                        self.assertEqual(err.exception.code,409)
                        compute_nodes.revoke(c,a["id"])
                        with self.assertRaises(urllib.error.HTTPError) as err:
                            rpc("claim",{"capability":"voxel.anatomy"})
                        self.assertEqual(err.exception.code,401)
                    finally:
                        http.shutdown()
                        http.server_close()
                        t.join()
                finally:c.close()
