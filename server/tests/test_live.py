"""Regression tests for isolated shared synthetic ICU workspaces."""
import unittest
from unittest.mock import patch
import os
import tempfile
from server.live_store import Store
from server.live import Registry, key_id
from fastapi.testclient import TestClient
from server.app import app
from server.live import Workspace, assess, registry

A={"Authorization":"Bearer "+"a"*64}
B={"Authorization":"Bearer "+"b"*64}

class LiveTests(unittest.TestCase):
    def setUp(self):
        with registry.lock:
            registry.sessions.clear()
            registry.store=None
        self.client=TestClient(app)
    def join(self,headers=A):
        res=self.client.post("/api/v1/live/join",headers=headers)
        self.assertEqual(res.status_code,200,res.text)
        return res.json()
    def action(self,action,headers=A,**fields):
        res=self.client.post("/api/v1/live/action",headers=headers,json=dict(action=action,**fields))
        self.assertEqual(res.status_code,200,res.text)
        return res.json()
    def test_shared_state_and_isolation(self):
        first=self.join()
        other=self.join(B)
        self.assertNotEqual(first["run_id"],other["run_id"])
        self.action("resize",value=14)
        with TestClient(app) as second:
            shared=second.get("/api/v1/live/state",headers=A).json()
            self.assertEqual(len(shared["beds"]),14)
            self.assertEqual(shared["run_id"],first["run_id"])
        self.assertEqual(len(self.client.get("/api/v1/live/state",headers=B).json()["beds"]),12)
        self.action("scenario",bed=4,value="critical")
        s=self.client.get("/api/v1/live/state",headers=A).json()
        self.assertEqual(s["beds"][3]["scenario"],"critical")
        self.assertEqual(s["beds"][3]["method"],"VG-TREND-1")
    def test_validation(self):
        self.assertEqual(self.client.get("/api/v1/live/state").status_code,401)
        self.assertEqual(self.client.get("/api/v1/live/state",headers=A).status_code,404)
        self.join()
        for body in [{"action":"resize","value":101},{"action":"resize","value":True},
                     {"action":"speed","value":3},{"action":"scenario","bed":999,"value":"critical"},
                     {"action":"scenario","bed":1,"value":"unknown"},{"action":"pause","unexpected":1}]:
            self.assertEqual(self.client.post("/api/v1/live/action",headers=A,json=body).status_code,422)
    def test_clock_pause_and_recovery(self):
        w=Workspace(0)
        w.advance(1);w.advance(1)
        self.assertEqual(w.tick,1)
        w.paused=True;w.advance(4)
        self.assertEqual(w.tick,1)
        w.paused=False;w.speed=2;w.advance(5)
        self.assertEqual(w.tick,3)
        p=w.beds[0];p.update(scenario="critical",elapsed=0)
        for _ in range(4):w.step()
        self.assertEqual(p["status"],"critical")
        self.assertTrue(any(a["bed"]==1 and not a["resolved"] for a in w.alerts))
        p.update(scenario="recovery",elapsed=0,recovery_start=p["severity"])
        for _ in range(12):w.step()
        self.assertEqual(p["status"],"stable")
        self.assertTrue(all(a["resolved"] for a in w.alerts if a["bed"]==1))
    def test_observation_model(self):
        p=dict(hr=82,spo=98,sys=122,temp=36.8,rr=16,history=[])
        self.assertEqual(assess(p)["risk"],5)
        q=dict(p,hr=132,spo=87,sys=79,temp=39.2,rr=32,history=[p]*10)
        self.assertEqual(assess(q)["risk"],94)
        self.assertEqual(assess(dict(q,scenario="normal")),assess(dict(q,scenario="critical")))
    def test_websocket(self):
        self.join()
        with self.client.websocket_connect("/api/v1/live/stream") as ws:
            ws.send_text("a"*64)
            frame=ws.receive_json()
            self.assertEqual(len(frame["beds"]),12)
            self.action("resize",value=13)
            frame=ws.receive_json()
            self.assertEqual(len(frame["beds"]),13)
        with self.client.websocket_connect("/api/v1/live/stream") as ws:
            ws.send_text("invalid")
            self.assertEqual(ws.receive()["code"],1008)
    def test_twin_replay_handover_vita(self):
        self.join()
        key=key_id(A["Authorization"])
        with registry.lock:
            w=registry.sessions[key]
            twin=w.beds[0]["twin_id"]
            w.beds[0].update(scenario="critical",elapsed=0)
            for _ in range(5):w.step()
        rows=self.client.get("/api/v1/live/replay/1",headers=A).json()["rows"]
        self.assertEqual(rows[-1]["twin_id"],twin)
        self.assertEqual(rows[-1]["status"],"critical")
        self.assertEqual(self.client.get("/api/v1/live/handover",headers=A).json()["counts"]["critical"],1)
        reply=self.client.post("/api/v1/live/vita",headers=A,json={"message":"why bed 1?"}).json()
        self.assertIn("Bed 1",reply["reply"])
        self.assertEqual(self.client.get("/api/v1/live/replay/1",headers=B).status_code,404)
        self.action("reset")
        self.assertEqual(self.client.get("/api/v1/live/replay/1",headers=A).json()["rows"],[])
    def test_checkpoint_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            self.check_store(Store(d+"/test.sqlite"))
    @unittest.skipUnless(os.environ.get("VG_TEST_POSTGRES"),"PostgreSQL integration not configured")
    def test_postgres_checkpoint(self):
        self.check_store(Store(os.environ["VG_TEST_POSTGRES"]))
    def check_store(self,store):
        key="checkpoint-test"
        store.delete(key)
        try:
            first=Registry();first.store=store
            w=first.get(key,True)
            w.beds[0].update(scenario="critical",elapsed=0)
            for _ in range(5):w.step()
            first.save(key,w,True)
            second=Registry();second.store=store
            restored=second.get(key)
            self.assertEqual(restored.run_id,w.run_id)
            self.assertEqual(restored.beds[0]["twin_id"],w.beds[0]["twin_id"])
            self.assertEqual(restored.replay,w.replay)
            self.assertEqual(restored.beds[0]["status"],"critical")
        finally:store.delete(key)
    def test_optional_vita_intent(self):
        self.join()
        with patch("server.live.vita_intent",return_value={"intent":"overview","bed":None}):
            reply=self.client.post("/api/v1/live/vita",headers=A,json={"message":"Give me the overall picture"}).json()
            self.assertIn("12 virtual beds",reply["reply"])
            self.assertIn("Local LLM intent",reply["mode"])
        with patch("server.live.vita_intent") as route:
            reply=self.client.post("/api/v1/live/vita",headers=A,json={"message":"Recommend treatment"}).json()
            self.assertIn("cannot diagnose",reply["reply"])
            route.assert_not_called()
    def test_care_reminders_and_completion(self):
        self.join()
        key=key_id(A["Authorization"])
        with registry.lock:
            w=registry.sessions[key]
            w.paused=True
            self.assertEqual(w.snapshot()["care_reminders"],[])
            for _ in range(15):w.step()
            self.assertEqual(w.snapshot()["care_reminders"][0]["state"],"due")
            for _ in range(5):w.step()
            self.assertEqual(w.snapshot()["care_reminders"][0]["state"],"overdue")
            twin=w.beds[0]["twin_id"]
        state=self.action("care_complete",bed=1,task_id=1,twin_id=twin)
        self.assertEqual(state["beds"][0]["care"][0]["state"],"completed")
        self.assertFalse(any(r["bed"]==1 and r["task"]==1 for r in state["care_reminders"]))
        self.assertEqual(self.client.post("/api/v1/live/action",headers=A,json={"action":"care_complete","bed":1,"task_id":2,"twin_id":"stale"}).status_code,409)
        self.assertEqual(self.client.post("/api/v1/live/action",headers=A,json={"action":"care_complete","bed":1,"task_id":3,"twin_id":twin}).status_code,409)
        response=self.client.post("/api/v1/live/vita",headers=A,json={"message":"What is the meal schedule for bed 1?"}).json()
        self.assertIn("Demo breakfast check",response["reply"])
        self.assertIn("completed",response["reply"])
    def test_dashboard(self):
        res=self.client.get("/live")
        self.assertEqual(res.status_code,200)
        self.assertIn("Connected ICU",res.text)
        self.assertIn("Smart ward heatmap",res.text)
        self.assertIn('no-store',res.headers["cache-control"])

if __name__=="__main__":
    unittest.main()
