import unittest
from fastapi.testclient import TestClient
from server.app import app
from server.live import registry,key_id
from server.trend_lab import summarize,describe

A={"Authorization":"Bearer "+"e"*64}
B={"Authorization":"Bearer "+"f"*64}

class TrendLabTests(unittest.TestCase):
    def test_descriptive_patterns(self):
        history=[dict(t=i,hr=70+2*i,spo=98,sys=120,temp=37,rr=16) for i in range(10)]
        r=summarize(history)
        self.assertEqual(r["hr"]["slope_per_demo_tick"],2)
        self.assertEqual(r["spo"]["direction"],"flat")
        history[-1]["hr"]+=40
        self.assertEqual(summarize(history)["hr"]["pattern"],"unusual_residual")
        self.assertEqual(summarize(history[:3])["hr"]["state"],"insufficient_data")
        self.assertEqual(summarize(history[:4]+history[5:])["hr"]["state"],"discontinuous_data")
    def test_authenticated_endpoint(self):
        with registry.lock:
            registry.sessions.clear()
            registry.store=None
        c=TestClient(app)
        path="/api/v1/live/trend-lab/1"
        self.assertEqual(c.get(path).status_code,401)
        self.assertEqual(c.post("/api/v1/live/join",headers=A).status_code,200)
        self.assertEqual(c.get(path,headers=B).status_code,404)
        with registry.lock:
            w=registry.sessions[key_id(A["Authorization"])]
            w.paused=True
            for _ in range(8):w.step()
            before=w.beds[0]["risk"]
        res=c.get(path+"?language=kn",headers=A)
        self.assertEqual(res.status_code,200)
        self.assertEqual(res.json()["language"],"kn")
        self.assertEqual(res.json()["metrics"]["hr"]["state"],"ready")
        self.assertEqual(res.headers["Cache-Control"],"no-store")
        self.assertEqual(c.get(path+"?language=xx",headers=A).status_code,422)
        reply=c.post("/api/v1/live/vita",headers=A,json={"message":"trend lab bed 1"}).json()
        self.assertIn("Educational analysis only",reply["reply"])
        with registry.lock:
            self.assertEqual(w.beds[0]["risk"],before)
    def test_languages(self):
        r=summarize([])
        for lang in ("en","hi","kn"):
            self.assertIn("0/5",describe(r,lang))
