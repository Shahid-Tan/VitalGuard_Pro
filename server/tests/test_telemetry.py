import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from server.app import app
from server import telemetry as t

BASE="/api/v1/telemetry"

class TelemetryTests(unittest.TestCase):
    def setUp(self):
        with t.LOCK:
            t.SESSIONS.clear()
            t.TOKENS.clear()
        self.c=TestClient(app)
        s=self.c.post(BASE+"/session")
        self.assertEqual(s.status_code,201)
        self.read={"Authorization":"Bearer "+s.json()["read_key"]}
        self.write={"Authorization":"Bearer "+s.json()["write_key"]}
    def send(self,seq=1,**kwargs):
        return self.c.post(BASE+"/sample",headers=self.write,json={"channel":1,"sequence":seq,"measured_at_ms":t.clock_ms(),"hr":81,**kwargs})
    def state(self):
        return self.c.get(BASE+"/state",headers=self.read).json()
    def test_external_only_and_permissions(self):
        self.assertEqual(self.c.get("/telemetry").status_code,200)
        self.assertEqual(self.state()["channels"],[])
        self.assertEqual(self.c.get(BASE+"/state",headers=self.write).status_code,403)
        self.assertEqual(self.c.get(BASE+"/state").status_code,401)
        self.assertEqual(self.c.post(BASE+"/sample",headers=self.read,json={}).status_code,403)
        self.assertEqual(self.send().status_code,201)
        c=self.state()["channels"][0]
        self.assertEqual(c["latest"]["hr"],81)
        self.assertIsNone(c["latest"]["spo"])
        self.assertFalse(c["stale"])
        self.assertEqual(self.state()["source"],"external_sender_unverified")
        another=self.c.post(BASE+"/session").json()
        self.assertEqual(self.c.get(BASE+"/state",headers={"Authorization":"Bearer "+another["read_key"]}).json()["channels"],[])
    def test_validation_duplicate_and_staleness(self):
        self.assertEqual(self.send(hr=999).status_code,422)
        self.assertEqual(self.send(name="Forbidden field").status_code,422)
        self.assertEqual(self.send(hr=None).status_code,422)
        self.assertEqual(self.send(measured_at_ms=t.clock_ms()-120000).status_code,422)
        self.assertEqual(self.send().status_code,201)
        self.assertEqual(self.send().status_code,409)
        self.assertEqual(self.send(2).status_code,429)
        with t.LOCK:
            s=next(iter(t.SESSIONS.values()))
            s["channels"][1]["received_mono"]-=6
        self.assertTrue(self.state()["channels"][0]["stale"])
        self.assertEqual(self.c.delete(BASE+"/session",headers=self.read).status_code,403)
        self.assertEqual(self.c.delete(BASE+"/session",headers=self.write).status_code,200)
        self.assertEqual(self.c.get(BASE+"/state",headers=self.read).status_code,403)
    def test_bounds_and_sender_timestamp(self):
        self.assertEqual(self.c.post(BASE+"/sample",headers=self.write,content=b"x"*3000).status_code,413)
        self.assertEqual(self.send(channel=17).status_code,422)
        self.assertEqual(self.send(measured_at_ms=t.clock_ms()-10000).status_code,201)
        self.assertTrue(self.state()["channels"][0]["stale"])
    def tearDown(self):
        with t.LOCK:
            t.SESSIONS.clear()
            t.TOKENS.clear()
