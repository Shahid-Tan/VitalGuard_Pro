"""Capture actual local synthetic UI screens; never use a production workspace."""
import os
import subprocess
import sys
import time
import tempfile
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

base="http://127.0.0.1:8766"
out=Path("docs/screenshots")
out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    env={**os.environ,"VITALGUARD_DB":tmp+"/archive.sqlite3","VG_LIVE_SQLITE":tmp+"/live.sqlite3","VG_HOSPITAL_DB":tmp+"/staff.sqlite3"}
    server=subprocess.Popen([sys.executable,"-m","uvicorn","server.app:app","--host","127.0.0.1","--port","8766"],env=env)
    try:
        for _ in range(80):
            try:
                urllib.request.urlopen(base+"/api/health",timeout=1).close()
                break
            except OSError:
                time.sleep(.25)
        else:
            raise RuntimeError("Local server failed to start")
        with sync_playwright() as p:
            browser=p.chromium.launch()
            page=browser.new_page(viewport={"width":1440,"height":960},device_scale_factor=1)
            def capture(name):
                page.wait_for_timeout(350)
                page.screenshot(path=str(out/(name+".png")),animations="disabled")
            page.goto(base+"/")
            page.locator("#quickEntry").click()
            page.locator("#page [data-bed='1']").first.wait_for()
            capture("command-center")
            page.locator('#page [data-go="patients:care"]').first.click()
            page.locator("#localCareBed").wait_for()
            capture("care-planner")
            page.goto(base+"/live")
            page.locator("#key").fill("a"*64)
            page.locator("#join").click()
            page.wait_for_function("document.querySelector('#connection').textContent.includes('Connected')")
            page.locator("#key").evaluate("el=>{el.value='';el.placeholder='Private demo key hidden'}")
            capture("connected-icu")
            page.goto(base+"/telemetry")
            page.locator("#create").click()
            page.locator("#writerBox").wait_for(state="visible")
            key=page.locator("#writer").input_value()
            now=int(time.time()*1000)
            for ch,hr in [(1,82),(2,77)]:
                response=page.request.post(base+"/api/v1/telemetry/sample",headers={"Authorization":"Bearer "+key},data={"channel":ch,"sequence":1,"measured_at_ms":now,"hr":hr,"spo":98,"sys":120,"dia":78,"temp":36.8,"rr":16})
                assert response.status==201
            page.wait_for_function("document.querySelector('#channels').children.length===2")
            page.locator("#reader").evaluate("el=>{el.value='';el.placeholder='Private demo key hidden'}")
            page.locator("#writer").evaluate("el=>el.value=''")
            capture("external-telemetry")
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)

readme=Path("README.md")
s=readme.read_text()
start="<!-- SCREENSHOT_GALLERY_START -->"
end="<!-- SCREENSHOT_GALLERY_END -->"
gallery="""Actual local 7.3.0 browser captures using fictional patients and synthetic test signals. These do not establish a live hospital connection or public deployment.

| ICU Command Center | Patient care planner |
| --- | --- |
| ![ICU command center](docs/screenshots/command-center.png) | ![Patient care planner](docs/screenshots/care-planner.png) |
| **Connected ICU workspace** | **External test telemetry** |
| ![Connected ICU](docs/screenshots/connected-icu.png) | ![External test telemetry](docs/screenshots/external-telemetry.png) |
"""
if s.count(start)!=1 or s.count(end)!=1:
    raise RuntimeError("README gallery markers missing")
readme.write_text(s.split(start)[0]+start+"\n"+gallery+end+s.split(end)[1])
