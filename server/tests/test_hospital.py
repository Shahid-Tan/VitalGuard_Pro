import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from server.app import app
from server.live import registry
from server import hospital

class HospitalTests(unittest.TestCase):
    def test_staff_roles_and_session_revocation(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"VG_HOSPITAL_DB":d+"/hospital.sqlite3","VG_HOSPITAL_SETUP_TOKEN":"x"*40,"VG_HOSPITAL_LOCAL_HTTP":"1"}):
            hospital.attempts.clear()
            with registry.lock:
                registry.sessions.clear()
                registry.store=None
            admin=TestClient(app,headers={"X-VG-Client":"hospital"})
            viewer=TestClient(app,headers={"X-VG-Client":"hospital"})
            clinician=TestClient(app,headers={"X-VG-Client":"hospital"})
            self.assertEqual(viewer.get("/api/v1/hospital/state").status_code,401)
            base="/api/v1/hospital"
            a={"username":"training-admin","password":"a-strong-demo-password","setup_token":"x"*40}
            self.assertEqual(admin.post(base+"/setup",json=a).status_code,200)
            self.assertEqual(admin.post(base+"/setup",json=a).status_code,409)
            self.assertEqual(admin.post(base+"/join",json={}).status_code,200)
            for role in ("viewer","clinician"):
                cred={"username":role,"password":"new-demo-password-"+role}
                self.assertEqual(admin.post(base+"/staff",json={**cred,"role":role}).status_code,200)
                client=viewer if role=="viewer" else clinician
                self.assertEqual(client.post(base+"/login",json=cred).status_code,200)
                self.assertEqual(client.post(base+"/join",json={}).status_code,200)
                self.assertEqual(client.get(base+"/staff").status_code,403)
                self.assertEqual(client.post(base+"/action",json={"action":"resize","value":13}).status_code,403)
            self.assertEqual(admin.post(base+"/action",json={"action":"resize","value":13}).status_code,200)
            self.assertEqual(len(viewer.get(base+"/state").json()["beds"]),13)
            twin=viewer.get(base+"/state").json()["beds"][0]["twin_id"]
            edit={"action":"care_profile","bed":1,"twin_id":twin,"name":"Fictional learner","age":50,"condition":"Demo"}
            self.assertEqual(viewer.post(base+"/action",json=edit).status_code,403)
            self.assertEqual(clinician.post(base+"/action",json=edit).status_code,200)
            self.assertEqual(viewer.get(base+"/state").json()["beds"][0]["name"],"Fictional learner")
            self.assertEqual(viewer.post(base+"/action",json={"action":"ack","alert_id":1}).status_code,403)
            self.assertEqual(clinician.post(base+"/action",json={"action":"ack","alert_id":999}).status_code,404)
            self.assertEqual(admin.post(base+"/action",headers={"X-VG-Client":"wrong"},json={"action":"pause"}).status_code,403)
            self.assertEqual(admin.get(base+"/audit").status_code,200)
            self.assertEqual(viewer.get(base+"/handover").status_code,200)
            state=admin.get(base+"/state").json()
            self.assertEqual(sum(w["beds"] for w in viewer.get(base+"/wards").json()["wards"]),13)
            transfer={"bed":1,"twin_id":twin,"run_id":state["run_id"],"from_ward":"ICU East","to_ward":"Training observation"}
            for client in (viewer,clinician):
                self.assertEqual(client.post(base+"/wards/transfer",json=transfer).status_code,403)
            self.assertEqual(admin.post(base+"/wards/transfer",headers={"X-VG-Client":"wrong"},json=transfer).status_code,403)
            self.assertEqual(admin.post(base+"/wards/transfer",json={**transfer,"to_ward":"unknown"}).status_code,422)
            self.assertEqual(admin.post(base+"/wards/transfer",json=transfer).status_code,200)
            self.assertEqual(admin.post(base+"/wards/transfer",json=transfer).status_code,409)
            self.assertEqual(viewer.get(base+"/state").json()["beds"][0]["ward"],"Training observation")
            report=viewer.get(base+"/ward-report",params={"ward":"Training observation"}).json()
            self.assertEqual(len(report["beds"]),1)
            self.assertEqual(report["beds"][0]["bed"],1)
            self.assertNotIn("Fictional learner",str(report))
            self.assertEqual(viewer.get(base+"/ward-report",params={"ward":"unknown"}).status_code,404)
            self.assertEqual(admin.post(base+"/staff/viewer/disable",json={}).status_code,200)
            self.assertEqual(viewer.get(base+"/wards").status_code,401)
            self.assertEqual(viewer.get(base+"/ward-report").status_code,401)
            self.assertEqual(viewer.get(base+"/state").status_code,401)
            self.assertEqual(admin.post(base+"/logout",json={}).status_code,200)
            self.assertEqual(admin.get(base+"/me").status_code,401)
            self.assertEqual(admin.get("/hospital").status_code,200)
