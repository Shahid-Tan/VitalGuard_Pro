"""Chromium smoke test for the isolated synthetic gateway."""
import os
import subprocess
import sys
import time
import urllib.request
import json
from playwright.sync_api import sync_playwright

origin="http://127.0.0.1:8767"
base=origin+"/api/v1/bench-gateway"
env={**os.environ,"VG_BENCH_READ_KEY":"r"*64,"VG_BENCH_WRITE_KEY":"w"*64}
server=subprocess.Popen([sys.executable,"-m","uvicorn","server.app:app","--host","127.0.0.1","--port","8767"],env=env)
def post(path,body):
    req=urllib.request.Request(base+path,json.dumps(body).encode(),{"Content-Type":"application/json","Authorization":"Bearer "+env["VG_BENCH_WRITE_KEY"]},method="POST")
    with urllib.request.urlopen(req,timeout=5) as res:
        return json.load(res)
try:
    for _ in range(80):
        try:
            urllib.request.urlopen(origin+"/api/health",timeout=1).close()
            break
        except OSError:
            time.sleep(.25)
    else:
        raise RuntimeError("Backend failed to start")
    post("/devices",{"device_id":"bench-1","adapter":"synthetic_ecg"})
    with sync_playwright() as p:
        browser=p.chromium.launch()
        for viewport in ({"width":1440,"height":900},{"width":390,"height":844}):
            page=browser.new_page(viewport=viewport)
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(origin+"/bench-gateway")
            page.locator("#key").fill(env["VG_BENCH_READ_KEY"])
            page.locator("#refresh").click()
            page.locator("#device option").wait_for(state="attached")
            now=int(time.time()*1000)
            post("/devices/bench-1/ecg",{"sequence":now,"measured_at_ms":now,"samples_mv":[0.1]*250})
            page.locator("#live").click()
            page.wait_for_function("document.querySelector('#meta').textContent.includes('sequence')")
            assert page.locator("#status").inner_text()=="receiving"
            page.locator("#play").click()
            page.wait_for_function("document.querySelector('#status').textContent.includes('Historical replay')")
            page.locator("#stop").click()
            assert page.locator("#status").inner_text()=="Stopped"
            post("/devices/bench-1/connection/disconnect",{})
            page.locator("#live").click()
            page.wait_for_function("document.querySelector('#status').textContent==='disconnected'")
            assert page.locator("#meta").inner_text()=="No current signal"
            post("/devices/bench-1/connection/connect",{})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), 'Mobile overflow'
            page.locator('#key').fill('wrong')
            assert page.locator('#registry').inner_text()==''
            assert page.locator('#device option').count()==0
            assert not errors,errors
            page.close()
        browser.close()
    print("Bench gateway desktop/mobile live, replay, stop and disconnect passed.")
finally:
    server.terminate()
    server.wait(timeout=10)
