import os
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

TMP = tempfile.TemporaryDirectory()
os.environ["VITALGUARD_DB"] = str(Path(TMP.name)/"test.sqlite3")
from server.app import app, DB_PATH

A = {"Authorization": "Bearer " + "a"*64}
B = {"Authorization": "Bearer " + "b"*64}
def reading(tick=1):
    return dict(run_id="c"*32,tick=tick,bed=1,recorded_at=1760000000+tick,
                hr=80,spo=98,sys=120,dia=78,temp=36.8,rr=16,score=0,risk=5,status="stable")

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
        for h in (A,B):
            self.client.delete("/api/archive",headers=h)

    def test_persistence_deduplication_and_isolation(self):
        r=self.client.post("/api/archive/sync",headers=A,json={"rows":[reading()]})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["stored"],1)
        self.assertTrue(DB_PATH.is_file())
        with TestClient(app) as c:
            r=c.post("/api/archive/sync",headers=A,json={"rows":[reading(),reading(2)]})
            self.assertEqual(r.json()["stored"],2)
            self.assertEqual(c.post("/api/archive/sync",headers=B,json={"rows":[]}).json()["stored"],0)
            self.assertEqual(c.post("/api/archive/sync",headers=A,json={"rows":[]}).json()["rows"][0]["tick"],1)
            self.assertEqual(c.delete("/api/archive",headers=A).status_code,200)
            self.assertEqual(c.post("/api/archive/sync",headers=A,json={"rows":[]}).json()["stored"],0)

    def test_validation(self):
        self.assertEqual(self.client.post("/api/archive/sync",json={"rows":[]}).status_code,401)
        for row in ({**reading(),"bed":101},{**reading(),"status":"<script>"},{**reading(),"patient_name":"example"},{**reading(),"spo":101}):
            self.assertEqual(self.client.post("/api/archive/sync",headers=A,json={"rows":[row]}).status_code,422)
        self.assertEqual(self.client.post("/api/archive/sync",headers=A,json={"rows":[reading()]*3601}).status_code,422)

    def test_expanded_bed_capacity(self):
        r=self.client.post("/api/archive/sync",headers=A,json={"rows":[{**reading(),"bed":100}]})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["rows"][0]["bed"],100)

    def test_web(self):
        self.assertEqual(self.client.get("/api/health").json()["storage"],"sqlite")
        self.assertIn("VitalGuard Pro",self.client.get("/").text)
        self.assertEqual(self.client.get("/manifest.webmanifest").json()["display"],"standalone")
        self.assertIn("vitalguard-",self.client.get("/sw.js").text)
        response=self.client.get("/icons/icon-192.png")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.content[:8],b"\x89PNG\r\n\x1a\n")
        self.assertEqual(self.client.get("/icons/icon-42.png").status_code,404)

if __name__=="__main__":
    unittest.main()
