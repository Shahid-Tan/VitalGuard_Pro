import os
import time
import unittest
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from server import bench_gateway as g

class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{"VG_BENCH_WRITE_KEY":"w"*32,"VG_BENCH_READ_KEY":"r"*32})
        self.env.start()
        self.addCleanup(self.env.stop)
        g.devices.clear()
        app=FastAPI()
        app.include_router(g.router)
        self.c=TestClient(app)
        self.w={"Authorization":"Bearer "+"w"*32}
        self.r={"Authorization":"Bearer "+"r"*32}
        self.base="/api/v1/bench-gateway"
        self.path=self.base+"/devices/bench-1"
        self.assertEqual(self.c.post(self.base+"/devices",headers=self.w,json={"device_id":"bench-1","adapter":"synthetic_ecg"}).status_code,201)
    def frame(self,i=1):
        return dict(sequence=i,measured_at_ms=int(time.time()*1000)+i,sample_rate_hz=250,samples_mv=[0.1]*250)
    def test_auth(self):
        self.assertEqual(self.c.get(self.base+"/devices").status_code,401)
        self.assertEqual(self.c.post(self.path+"/ecg",headers=self.r,json=self.frame()).status_code,401)
    def test_recording_and_duplicate(self):
        f=self.frame()
        self.assertEqual(self.c.post(self.path+"/ecg",headers=self.w,json=f).status_code,200)
        self.assertEqual(self.c.post(self.path+"/ecg",headers=self.w,json=f).status_code,409)
        self.assertEqual(self.c.get(self.path+"/recording",headers=self.r).json()["frames"],[f])
    def test_validation(self):
        f=self.frame();f["samples_mv"]=[0.1]
        self.assertEqual(self.c.post(self.path+"/ecg",headers=self.w,json=f).status_code,422)
        f=self.frame();f["patient_id"]="not-allowed"
        self.assertEqual(self.c.post(self.path+"/ecg",headers=self.w,json=f).status_code,422)
    def test_disconnect(self):
        self.assertEqual(self.c.post(self.path+"/connection/disconnect",headers=self.w).status_code,200)
        self.assertEqual(self.c.post(self.path+"/ecg",headers=self.w,json=self.frame()).status_code,409)
    def test_stale(self):
        self.c.post(self.path+"/ecg",headers=self.w,json=self.frame())
        g.devices["bench-1"]["received"]-=6
        self.assertEqual(self.c.get(self.base+"/devices",headers=self.r).json()[0]["status"],"stale")
    def test_bounded(self):
        for i in range(65):
            self.assertEqual(self.c.post(self.path+"/ecg",headers=self.w,json=self.frame(i)).status_code,200)
        self.assertEqual(len(self.c.get(self.path+"/recording",headers=self.r).json()["frames"]),60)
    def test_disabled(self):
        with patch.dict(os.environ,{"VG_BENCH_WRITE_KEY":""}):
            self.assertEqual(self.c.get(self.base+"/devices",headers=self.r).status_code,503)

    def test_latest_and_old_measurement(self):
        self.assertIsNone(self.c.get(self.path+"/latest",headers=self.r).json()["frame"])
        f=self.frame()
        self.assertEqual(self.c.post(self.path+"/ecg",headers=self.w,json=f).status_code,200)
        self.assertEqual(self.c.get(self.path+"/latest",headers=self.r).json()["frame"],f)
        g.devices["bench-1"]["measured"]-=6000
        self.assertIsNone(self.c.get(self.path+"/latest",headers=self.r).json()["frame"])
        self.assertEqual(len(self.c.get(self.path+"/recording",headers=self.r).json()["frames"]),1)
    def test_latest_requires_read_key(self):
        self.assertEqual(self.c.get(self.path+"/latest",headers=self.w).status_code,401)
