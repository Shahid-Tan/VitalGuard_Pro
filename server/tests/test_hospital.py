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

    def test_synthetic_patient_record_tracker_permissions_and_snapshots(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"VG_HOSPITAL_DB":d+"/hospital.sqlite3","VG_HOSPITAL_SETUP_TOKEN":"x"*40,"VG_HOSPITAL_LOCAL_HTTP":"1"}):
            hospital.attempts.clear()
            with registry.lock:
                registry.sessions.clear()
                registry.store=None
            headers={"X-VG-Client":"hospital"}
            admin=TestClient(app,headers=headers)
            clinician=TestClient(app,headers=headers)
            viewer=TestClient(app,headers=headers)
            base="/api/v1/hospital"
            setup={"username":"record-admin","password":"record-admin-password-123","setup_token":"x"*40}
            self.assertEqual(admin.post(base+"/setup",json=setup).status_code,200)
            self.assertEqual(admin.post(base+"/join",json={}).status_code,200)
            for username,role,client in (("record-clinician","clinician",clinician),("record-viewer","viewer",viewer)):
                cred={"username":username,"password":"record-user-password-123"}
                self.assertEqual(admin.post(base+"/staff",json={**cred,"role":role}).status_code,200)
                self.assertEqual(client.post(base+"/login",json=cred).status_code,200)
            state=admin.get(base+"/state").json()
            patient=state["beds"][0]
            listing=admin.get(base+"/records")
            self.assertEqual(listing.status_code,200)
            first=listing.json()["patients"][0]
            self.assertEqual(first["bed"],1)
            self.assertNotIn("name",first)
            self.assertNotIn("age",first)
            self.assertEqual(first["records"],[])
            payload={"bed":patient["id"],"twin_id":patient["twin_id"],"run_id":state["run_id"],
                     "event_type":"follow_up_required","follow_up_minutes":30}
            saved=clinician.post(base+"/records",json=payload)
            self.assertEqual(saved.status_code,200)
            self.assertEqual(saved.json()["event_type"],"follow_up_required")
            rows=viewer.get(base+"/records").json()["patients"]
            entry=rows[0]["records"][0]
            self.assertEqual(entry["actor"],"record-clinician")
            self.assertEqual(entry["status"],patient["status"])
            self.assertAlmostEqual(entry["hr"],patient["hr"])
            self.assertEqual(entry["follow_up_state"],"pending")
            self.assertEqual(viewer.post(base+"/records",json=payload).status_code,403)
            self.assertEqual(clinician.post(base+"/records",json={**payload,"twin_id":"0"*16}).status_code,409)
            self.assertEqual(clinician.post(base+"/records",json={**payload,"event_type":"follow_up_required","follow_up_minutes":20}).status_code,422)
            self.assertEqual(clinician.post(base+"/records",json={**payload,"note":"real patient details"}).status_code,422)
            completed={**payload,"event_type":"follow_up_completed"}
            completed.pop("follow_up_minutes")
            self.assertEqual(clinician.post(base+"/records",json=completed).status_code,200)
            timeline=admin.get(base+"/records").json()["patients"][0]["records"]
            self.assertEqual(timeline[0]["event_type"],"follow_up_completed")
            self.assertEqual(timeline[1]["event_type"],"follow_up_required")
            with registry.lock:
                workspace=next(iter(registry.sessions.values()))
                for _ in range(4):
                    workspace.step()
            report=admin.get(base+"/ward-report").json()
            self.assertEqual(report["report_schema"],"vitalguard.ward-report.v2")
            self.assertEqual(report["summary"]["total_beds"],12)
            self.assertIn("status_percentages",report["summary"])
            self.assertIn("findings",report["analysis"])
            first=next(b for b in report["beds"] if b["bed"]==1)
            self.assertGreaterEqual(first["recent_trend"]["sample_count"],2)
            self.assertIn("hr",first["recent_trend"]["metrics"])
            self.assertEqual(first["staff_workflow"]["entry_count"],2)
            self.assertEqual(first["staff_workflow"]["event_counts"]["follow_up_required"],1)
            self.assertIsNone(first["staff_workflow"]["open_follow_up"])
            self.assertEqual(first["handover"]["i_pass"]["synthesis_by_receiver"]["status"],"not_captured")
            self.assertIn("action_list",first["handover"]["i_pass"])
            self.assertNotIn("record-clinician",str(report))
            self.assertNotIn("Fictional learner",str(report))

