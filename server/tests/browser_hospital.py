import os, subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as d:
    env={**os.environ,"VG_HOSPITAL_DB":d+"/hospital.sqlite3","VG_HOSPITAL_SETUP_TOKEN":"test-only-"+"x"*40,"VG_HOSPITAL_LOCAL_HTTP":"1"}
    server=subprocess.Popen([sys.executable,"-m","uvicorn","server.app:app","--host","127.0.0.1","--port","8766"],env=env)
    try:
        for _ in range(80):
            try:
                urllib.request.urlopen("http://127.0.0.1:8766/api/health",timeout=1).close()
                break
            except OSError:time.sleep(.25)
        else:raise RuntimeError("Backend failed to start")
        with sync_playwright() as p:
            browser=p.chromium.launch()
            admin=browser.new_context(viewport={"width":1440,"height":900}).new_page()
            viewer=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True).new_page()
            errors=[]
            for page in (admin,viewer):page.on("pageerror",lambda e:errors.append(str(e)))
            url="http://127.0.0.1:8766/hospital"
            admin.goto(url)
            admin.locator("#setupToken").fill(env["VG_HOSPITAL_SETUP_TOKEN"])
            admin.locator("#username").fill("test-admin")
            admin.locator("#password").fill("test-admin-password-123")
            admin.locator("#login").click()
            admin.locator("#adminPanel").wait_for(state="visible")
            admin.locator("#recordBoard").wait_for(state="visible")
            admin.wait_for_function("document.querySelector('#recordBoard').textContent.includes('VG-BED-01-')")
            assert "😊" in admin.locator("#recordBoard").inner_text()
            admin.locator("#recordEvent").select_option("handover_completed")
            admin.locator("#recordSave").click()
            admin.wait_for_function("document.querySelector('#recordTimeline').textContent.includes('Shift handover completed')")
            admin.locator("#newUser").fill("test-viewer")
            admin.locator("#newPass").fill("test-viewer-password-123")
            admin.locator("#staffForm button").click()
            admin.wait_for_function("document.querySelector('#staffList').textContent.includes('test-viewer')")
            viewer.goto(url)
            viewer.locator("#username").fill("test-viewer")
            viewer.locator("#password").fill("test-viewer-password-123")
            viewer.locator("#login").click()
            viewer.locator("#workspace").wait_for(state="visible")
            assert viewer.locator("#resize").is_disabled()
            assert viewer.locator("#careName").is_disabled()
            assert viewer.locator("#taskSave").is_disabled()
            assert viewer.locator("#recordSave").is_disabled()
            viewer.wait_for_function("document.querySelector('#recordTimeline').textContent.includes('Shift handover completed')")
            assert viewer.locator("#adminPanel").is_hidden()
            admin.locator("#count").fill("14")
            admin.locator("#resize").click()
            viewer.wait_for_function("document.querySelectorAll('#beds .bed').length===14")
            assert viewer.locator("#wardTransfer").is_disabled()
            admin.locator("#wardTarget").select_option("Training observation")
            admin.once("dialog",lambda dialog:dialog.accept())
            admin.locator("#wardTransfer").click()
            viewer.wait_for_function("Array.from(document.querySelector('#wardFilter').options).some(o=>o.value==='Training observation')")
            viewer.locator("#wardFilter").select_option("Training observation")
            viewer.wait_for_function("document.querySelectorAll('#beds .bed').length===1")
            with viewer.expect_download() as download:
                viewer.locator("#wardReport").click()
            assert download.value.suggested_filename=="VitalGuard-training-ward-report.json"
            with viewer.expect_download() as printable:
                viewer.locator("#wardPrintReport").click()
            assert printable.value.suggested_filename=="VitalGuard-training-ward-handover-report.html"
            printable_html=Path(printable.value.path()).read_text(encoding="utf-8")
            assert "I-PASS" in printable_html
            assert "Observed recent changes" in printable_html
            assert "Educational simulation only" in printable_html
            assert viewer.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),"Mobile overflow"
            viewer.locator("#leave").click()
            viewer.locator("#loginForm").wait_for(state="visible")
            assert not errors,errors
            browser.close()
        print("Hospital setup/login, shared monitoring, viewer restrictions and mobile logout passed.")
    finally:
        server.terminate();server.wait(timeout=10)
