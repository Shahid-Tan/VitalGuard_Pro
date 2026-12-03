"""7.2 fictional care editor and conversational context regression tests."""
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from server.app import app
from server.live import registry,key_id

H={"Authorization":"Bearer "+"c"*64}

class CareEditorTests(unittest.TestCase):
    def setUp(self):
        with registry.lock:
            registry.sessions.clear()
            registry.store=None
        self.c=TestClient(app)
        self.state=self.c.post("/api/v1/live/join",headers=H).json()
        self.twin=self.state["beds"][0]["twin_id"]
        self.action("pause",bed=None)
    def action(self,action,**kw):
        body={"action":action,"bed":1,"twin_id":self.twin,**kw}
        return self.c.post("/api/v1/live/action",headers=H,json=body)
    def test_profile_schedule_edit_cancel(self):
        r=self.action("care_profile",name="Fictional Alex",age=45,condition="Fictional training history",notes="Training restriction")
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["beds"][0]["name"],"Fictional Alex")
        self.assertEqual(self.action("care_profile",name="Test",age=12,condition="Demo").status_code,422)
        r=self.action("care_save",label="Demo evening check",kind="routine",due=1)
        self.assertEqual(r.status_code,200,r.text)
        t=r.json()["beds"][0]["care"][-1]
        self.assertEqual(t["due"],1)
        self.assertEqual(self.action("care_save",task_id=t["id"],label="Edited demo check",kind="meal",due=4).status_code,200)
        with registry.lock:
            w=registry.sessions[key_id(H["Authorization"])]
            for _ in range(4):w.step()
        s=self.c.get("/api/v1/live/state",headers=H).json()
        self.assertTrue(any(x["task"]==t["id"] and x["bed"]==1 for x in s["care_reminders"]))
        r=self.action("care_cancel",task_id=t["id"])
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["beds"][0]["care"][-1]["state"],"cancelled")
        self.assertFalse(any(x["task"]==t["id"] and x["bed"]==1 for x in r.json()["care_reminders"]))
        self.assertEqual(self.action("care_complete",task_id=t["id"]).status_code,409)
        self.assertEqual(self.action("care_save",task_id=t["id"],label="Rewrite history",kind="meal",due=8).status_code,409)
        self.assertEqual(self.action("care_profile",twin_id="stale",name="Test",age=44,condition="Demo").status_code,409)
    def test_context_and_general_chat(self):
        r=self.c.post("/api/v1/live/vita",headers=H,json={"message":"Tell me about bed 2","bed":1}).json()
        self.assertEqual(r["context_bed"],2)
        follow=self.c.post("/api/v1/live/vita",headers=H,json={"message":"When is her meal?","bed":1,"context_bed":2,"context_twin":r["context_twin"]}).json()
        self.assertIn("Bed 2",follow["reply"])
        self.assertIn("Demo breakfast check",follow["reply"])
        with patch("server.live.general_chat",return_value="A computer is a programmable machine.") as model:
            answer=self.c.post("/api/v1/live/vita",headers=H,json={"message":"general: What is a computer?"}).json()
            self.assertIn("programmable machine",answer["reply"])
            model.assert_called_once_with("What is a computer?")
            model.reset_mock()
            answer=self.c.post("/api/v1/live/vita",headers=H,json={"message":"general: Which medication should I take?"}).json()
            self.assertIn("does not handle",answer["reply"])
            model.assert_not_called()

    def test_release_and_full_day_template(self):
        self.assertEqual(self.c.get("/api/version").json()["version"],"7.2.1")
        labels=[a["label"] for a in self.state["beds"][0]["care"]]
        self.assertIn("Demo lunch check",labels)
        self.assertIn("Demo dinner check",labels)
        self.assertIn("Demo evening tablet order check",labels)
        result=self.c.post("/api/v1/live/vita",headers=H,json={"message":"When is the next meal for bed 1?"}).json()
        self.assertIn("Demo breakfast check",result["reply"])
        self.assertNotIn("Demo lunch check",result["reply"])
        self.assertNotIn("Demo medication order check",result["reply"])
