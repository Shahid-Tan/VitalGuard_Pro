"""Desktop/mobile browser coverage for the synthetic Signal Integrity Lab."""
import json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ORIGIN = "http://127.0.0.1:8769"
SCENARIOS = {"nominal":"GOOD","missing":"REVIEW","stale":"POOR","duplicate":"POOR","flatline":"REVIEW","out_of_range":"POOR","irregular":"REVIEW"}
with tempfile.TemporaryDirectory() as tmp:
    env = {**os.environ, "VITALGUARD_DB": str(Path(tmp) / "quality-lab.sqlite3")}
    server = subprocess.Popen([sys.executable,"-m","uvicorn","server.app:app","--host","127.0.0.1","--port","8769"],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(ORIGIN+"/api/health",timeout=1).close()
                break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError("Signal Integrity Lab backend failed to start")
        with sync_playwright() as p:
            browser=p.chromium.launch()
            for viewport in ({"width":1440,"height":950},{"width":390,"height":844}):
                page=browser.new_page(viewport=viewport,is_mobile=viewport["width"]<600,has_touch=viewport["width"]<600)
                errors=[]
                page.on("pageerror",lambda error:errors.append(str(error)))
                response=page.goto(ORIGIN+"/quality-lab")
                assert response and response.status==200
                assert "Signal Integrity" in page.title()
                for scenario,expected in SCENARIOS.items():
                    page.locator('[data-scenario="'+scenario+'"]').click()
                    page.locator("#analyze").click()
                    page.wait_for_function("(expected)=>document.querySelector('#statusBadge').textContent===expected",arg=expected)
                    assert page.locator("#samples tr").count()>=1
                    assert page.locator("#metrics").inner_text().strip()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),"Quality lab overflowed viewport"
                with page.expect_download() as download_info:
                    page.locator("#export").click()
                download=download_info.value
                assert download.suggested_filename=="VitalGuard-Signal-Integrity-Report.json"
                output=Path(tmp)/download.suggested_filename
                download.save_as(output)
                report=json.loads(output.read_text())
                assert report["method"]=="VG-DQ-1 deterministic integrity checks"
                assert "patient" in report["scope"]
                assert not errors,errors
                page.close()
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
print("Signal Integrity Lab desktop/mobile scenarios, integrity results and JSON export passed.")
