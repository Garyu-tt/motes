import tempfile, unittest
from pathlib import Path
import server

class BootstrapTest(unittest.TestCase):
    def test_initialization_and_password_hash(self):
        old=server.DATA,server.DB
        try:
            with tempfile.TemporaryDirectory() as temp:
                server.DATA=Path(temp)/"state"
                server.DB=server.DATA/"motes.sqlite"
                server.init()
                with server.connect() as db:
                    a=db.execute("SELECT * FROM admin").fetchone()
                    self.assertEqual(a["rotate"],1)
                    self.assertEqual(a["hash"],server.digest("admin",a["salt"]))
                    self.assertNotEqual(a["hash"],"admin")
                server.init()
                with server.connect() as db:
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM admin").fetchone()[0],1)
        finally:
            server.DATA,server.DB=old

if __name__=="__main__": unittest.main()
