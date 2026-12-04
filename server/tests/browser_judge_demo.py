"""Responsive Chromium test for Judge Demo Mode and its live workspace."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ORIGIN = "http://127.0.0.1:8768"

with tempfile.TemporaryDirectory() as tmp:
    env = {**os.environ, "VITALGUARD_DB": str(Path(tmp) / "judge-demo.sqlite3")}
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "server.app:app", "--host", "127.0.0.1", "--port", "8768"],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
    )
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(ORIGIN + "/api/health", timeout=1).close()
                break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError("Judge demo backend failed to start")

        with sync_playwright() as p:
            browser = p.chromium.launch()
            for viewport in ({"width": 1440, "height": 950}, {"width": 390, "height": 844}):
                page = browser.new_page(viewport=viewport, is_mobile=viewport["width"] < 600, has_touch=viewport["width"] < 600)
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                response = page.goto(ORIGIN + "/judge-demo")
                assert response and response.status == 200
                assert "Judge Demo Mode" in page.title()
                assert page.locator("h1").inner_text().startswith("From signal to")
                page.locator("#startDemo").click()
                page.wait_for_function("document.querySelector('#connectionText').textContent.includes('Connected')", timeout=15000)
                assert page.locator("#bedSelect option").count() == 12
                page.locator("#criticalScenario").click()
                page.wait_for_function("document.querySelector('#statusPill').dataset.state === 'critical'", timeout=15000)
                page.wait_for_function("Number(document.querySelector('#riskNumber').textContent.match(/\\d+/)?.[0]) >= 55", timeout=15000)
                assert page.locator("#bedSelect").input_value() == "4"
                assert page.locator("#patientName").inner_text().endswith(" · Bed 04")
                assert page.locator("#reasons li:not(.empty)").count() >= 1
                page.locator("#recoverScenario").click()
                page.wait_for_function("document.querySelector('#statusPill').dataset.state === 'stable'", timeout=20000)
                assert page.locator("#careList").inner_text().strip()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), "Judge page overflowed its viewport"
                with page.expect_download() as download_info:
                    page.locator("#exportReport").click()
                download = download_info.value
                assert download.suggested_filename == "VitalGuard-Pro-Judge-Brief.json"
                output = Path(tmp) / download.suggested_filename
                download.save_as(output)
                report = json.loads(output.read_text())
                assert report["mode"] == "Judge Demo Mode"
                assert report["scope"].startswith("Fictional educational simulation")
                assert "workspace_key" not in report and "key" not in report
                assert report["handover"]["scope"] == "synthetic educational summary"
                assert sum(report["handover"]["counts"].values()) == 12
                assert not page.evaluate("Object.keys(localStorage).some(k => /workspace.*key/i.test(k))")
                assert not errors, errors
                page.close()
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)

print("Judge Demo Mode desktop/mobile scenario, explanation, recovery and report export passed.")
