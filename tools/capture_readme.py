"""Capture real local 8.3.0 showcase pages; never access a production workspace."""
import math
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

base = "http://127.0.0.1:8766"
out = Path("docs/screenshots/showcase")
out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    env = {k:v for k,v in os.environ.items() if not k.startswith(("VG_", "VITALGUARD_"))}
    env.update(VITALGUARD_DB=tmp+"/archive.sqlite3", VG_LIVE_SQLITE=tmp+"/live.sqlite3",
               VG_HOSPITAL_DB=tmp+"/staff.sqlite3", VG_HOSPITAL_LOCAL_HTTP="1",
               VG_HOSPITAL_SETUP_TOKEN=secrets.token_hex(32),
               VG_BENCH_READ_KEY=secrets.token_hex(32), VG_BENCH_WRITE_KEY=secrets.token_hex(32))
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "server.app:app",
                               "--host", "127.0.0.1", "--port", "8766"], env=env)
    try:
        for _ in range(80):
            try:
                urllib.request.urlopen(base+"/api/health", timeout=1).close()
                break
            except OSError:
                time.sleep(.25)
        else:
            raise RuntimeError("Local server failed to start")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            def new_page():
                return browser.new_page(viewport={"width":1440,"height":960}, device_scale_factor=1)
            def capture(page, name, full=False):
                page.wait_for_timeout(350)
                page.screenshot(path=str(out/(name+".png")), animations="disabled", full_page=full)
                print("Captured", name, flush=True)
            page = new_page()
            page.goto(base+"/")
            page.locator("#quickEntry").wait_for(state="visible")
            capture(page,"login")
            page.locator("#quickEntry").click()
            page.locator("#page [data-bed='1']").first.wait_for()
            capture(page,"command-center")
            page.locator('#page [data-go="patients:care"]').first.click()
            page.locator("#localCareBed").wait_for()
            capture(page,"care-planner")
            page.close()

            page = new_page()
            page.goto(base+"/live")
            page.locator("#key").fill(secrets.token_hex(32))
            page.locator("#join").click()
            page.wait_for_function("document.querySelector('#connection').textContent.includes('Connected')")
            page.locator("#key").evaluate("el=>{el.value='';el.placeholder='Private demo key hidden'}")
            capture(page,"connected-icu")
            page.close()

            page = new_page()
            page.goto(base+"/hospital")
            page.locator("#setupToken").fill(env["VG_HOSPITAL_SETUP_TOKEN"])
            page.locator("#username").fill("showcase-admin")
            page.locator("#password").fill(secrets.token_hex(24))
            page.locator("#login").click()
            page.locator("#adminPanel").wait_for(state="visible")
            page.locator("#beds .bed").first.wait_for()
            capture(page,"hospital")
            page.locator("#recordBoard").wait_for(state="visible")
            page.wait_for_function("document.querySelector('#recordBoard').textContent.includes('VG-BED-01-')")
            page.locator("#recordEvent").select_option("handover_completed")
            page.locator("#recordSave").click()
            page.wait_for_function("document.querySelector('#recordTimeline').textContent.includes('Shift handover completed')")
            page.locator("#recordSection").scroll_into_view_if_needed()
            capture(page,"patient-record-tracker")
            page.close()

            page = new_page()
            page.goto(base+"/telemetry")
            page.locator("#create").click()
            page.locator("#writerBox").wait_for(state="visible")
            key = page.locator("#writer").input_value()
            now = int(time.time()*1000)
            for ch,hr in [(1,82),(2,77)]:
                response = page.request.post(base+"/api/v1/telemetry/sample",
                    headers={"Authorization":"Bearer "+key},
                    data={"channel":ch,"sequence":1,"measured_at_ms":now,"hr":hr,
                          "spo":98,"sys":120,"dia":78,"temp":36.8,"rr":16})
                assert response.status==201
            page.wait_for_function("document.querySelector('#channels').children.length===2")
            page.locator("#reader").evaluate("el=>{el.value='';el.placeholder='Private demo key hidden'}")
            page.locator("#writer").evaluate("el=>el.value=''")
            capture(page,"external-telemetry",True)
            page.close()

            page = new_page()
            gateway = base+"/api/v1/bench-gateway"
            headers = {"Authorization":"Bearer "+env["VG_BENCH_WRITE_KEY"]}
            response = page.request.post(gateway+"/devices",headers=headers,
                data={"device_id":"bench-1","adapter":"synthetic_ecg"})
            assert response.status==201
            page.goto(base+"/bench-gateway")
            page.locator("#key").fill(env["VG_BENCH_READ_KEY"])
            page.locator("#refresh").click()
            page.locator("#device option").wait_for(state="attached")
            now = int(time.time()*1000)
            samples = [round(.15*math.sin(i*.08)+.9*math.exp(-((i%83-25)/3)**2),4) for i in range(250)]
            response = page.request.post(gateway+"/devices/bench-1/ecg",headers=headers,
                data={"sequence":1,"measured_at_ms":now,"samples_mv":samples})
            assert response.status==200
            page.locator("#live").click()
            page.wait_for_function("document.querySelector('#meta').textContent.includes('sequence')")
            page.locator("#key").evaluate("el=>{el.value='';el.placeholder='Private demo key hidden'}")
            capture(page,"bench-gateway")
            page.close()

            page = new_page()
            page.goto(base+"/judge-demo")
            page.locator("#startDemo").click()
            page.wait_for_function("document.querySelector('#connectionText').textContent.includes('Connected')")
            page.locator("#criticalScenario").click()
            page.wait_for_function("document.querySelector('#statusPill').dataset.state === 'critical'",timeout=15000)
            capture(page,"judge-demo",True)
            page.close()
            page = new_page()
            page.goto(base+"/quality-lab")
            page.locator('[data-scenario="duplicate"]').click()
            page.locator("#analyze").click()
            page.wait_for_function("document.querySelector('#statusBadge').textContent==='POOR'")
            capture(page,"quality-lab",True)
            page.close()
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)

readme = Path("README.md")
s = readme.read_text()
start = "<!-- SCREENSHOT_GALLERY_START -->"
end = "<!-- SCREENSHOT_GALLERY_END -->"
gallery = "Actual local 8.3.0 Forest & Ivory Showcase browser captures using isolated fictional workspaces and synthetic signals. These are source-build screenshots, not evidence of hosted deployment.\n\n| Login | ICU command center |\n| --- | --- |\n| ![Forest & Ivory login](docs/screenshots/showcase/login.png) | ![ICU command center](docs/screenshots/showcase/command-center.png) |\n| **Patient care planner** | **Connected ICU** |\n| ![Patient care planner](docs/screenshots/showcase/care-planner.png) | ![Connected ICU](docs/screenshots/showcase/connected-icu.png) |\n| **Hospital training portal** | **External test telemetry** |\n| ![Hospital training portal](docs/screenshots/showcase/hospital.png) | ![External test telemetry](docs/screenshots/showcase/external-telemetry.png) |\n| **ECG bench lab** | **Judge Demo Mode** |\n| ![Synthetic ECG bench lab](docs/screenshots/showcase/bench-gateway.png) | ![Judge Demo Mode](docs/screenshots/showcase/judge-demo.png) |\n| **Signal Integrity Lab** | **Patient record tracker** |\n| ![Signal Integrity Lab](docs/screenshots/showcase/quality-lab.png) | ![Patient record tracker](docs/screenshots/showcase/patient-record-tracker.png) |\n"
if s.count(start)!=1 or s.count(end)!=1:
    raise RuntimeError("README gallery markers missing")
readme.write_text(s.split(start)[0]+start+"\n"+gallery+end+s.split(end)[1])
