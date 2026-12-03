"""Browser smoke test against a temporary local server; no real patient data."""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as tmp:
    env={**os.environ,"VITALGUARD_DB":str(Path(tmp)/"browser.sqlite3")}
    server=subprocess.Popen([sys.executable,"-m","uvicorn","server.app:app","--host","127.0.0.1","--port","8765"],env=env)
    try:
        url="http://127.0.0.1:8765"
        for _ in range(100):
            try:
                urllib.request.urlopen(url+"/api/health",timeout=1).close()
                break
            except Exception:
                time.sleep(.1)
        else:
            raise RuntimeError("Server failed to start")
        with sync_playwright() as p:
            for browser_type,device in [(p.chromium,"Pixel 7"),(p.webkit,"iPhone 13")]:
                browser=browser_type.launch(headless=True)
                context=browser.new_context(**p.devices[device])
                page=context.new_page()
                errors=[]
                page.on("pageerror",lambda e: errors.append(str(e)))
                page.goto(url,wait_until="domcontentloaded")
                page.locator("#quickEntry").click()
                page.wait_for_function("typeof dbReady !== 'undefined' && dbReady && archiveRows.length >= 12")
                page.evaluate("navigate('patients','all')")
                page.locator("#addPatientBed").click()
                page.wait_for_function("demo.beds.length===13 && document.querySelector('#activeBedCount').textContent==='13'")
                page.locator("#managePatientBeds").click()
                page.locator("#bedCountInput").fill("20")
                page.locator("#saveBedCount").click()
                page.wait_for_function("demo.beds.length===20 && archiveRows.some(x=>x.bed===20)")
                run=page.evaluate("runId")
                key=page.evaluate("newWorkspaceKey()")
                page.evaluate("async key => { await persist(); await syncArchive(key); }",key)
                page.evaluate("navigate('database','archive')")
                page.wait_for_function("document.querySelector('#dbSize')?.textContent.includes('IndexedDB')")
                page.reload(wait_until="domcontentloaded")
                page.locator("#quickEntry").click()
                page.wait_for_function("typeof dbReady !== 'undefined' && dbReady && archiveRows.length >= 12")
                assert page.evaluate("runId")==run,"Run did not persist across reload"
                assert page.evaluate("demo.beds.length")==20,"Bed count did not persist"
                page.evaluate("navigate('patients','all')")
                page.once("dialog",lambda d:d.accept())
                page.locator("#managePatientBeds").click()
                page.locator("#bedCountInput").fill("15")
                page.locator("#saveBedCount").click()
                page.wait_for_function("demo.beds.length===15 && archiveRows.some(x=>x.bed===20)")
                assert page.evaluate("optionsBeds(true).includes('value=\\\"20\\\"')"),"Removed bed history not selectable"
                assert not errors,errors
                second=browser.new_context(**p.devices[device])
                other=second.new_page()
                other.goto(url,wait_until="domcontentloaded")
                other.locator("#quickEntry").click()
                other.wait_for_function("typeof dbReady !== 'undefined' && dbReady && archiveRows.length >= 12")
                assert other.evaluate("runId")!=run
                other.evaluate("async key => await syncArchive(key)",key)
                assert other.evaluate("run => archiveRows.some(x=>x.run_id===run)",run),"Shared archive did not sync"
                print(f"{browser_type.name}: local persistence and private workspace sync passed",flush=True)
                second.close()
                context.close()
                browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
