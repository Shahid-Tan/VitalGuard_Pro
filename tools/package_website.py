"""Build a clean, directly deployable ZIP from tracked source; boot-test extracted files."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

VERSION = "8.4.0"
PATHS = ["main.py", "requirements.txt", "server", "app/src/main/assets",
         "tools", "Dockerfile", "compose.yaml", "README.md", "PRIVACY.md",
         "DOWNLOAD.md", "docs/BENCH_GATEWAY_V8.md", "docs/V8.1.1_STABILITY.md", "docs/V8.2_TREND_LAB.md", "docs/V8.3_HOSPITAL_MANAGEMENT.md", "docs/SIGNAL_QUALITY_LAB.md", "docs/PATIENT_RECORD_TRACKER.md", "docs/V8.4_STABILITY.md"]
REQUIRED = {"main.py", "requirements.txt", "server/app.py", "server/requirements.txt",
            "server/ward_management.py", "server/trend_lab.py", "server/bench_gateway.py", "server/bench_gateway.html",
            "server/live.html", "server/hospital.html", "server/telemetry.html", "server/judge_demo.html", "server/quality_lab.html", "server/quality_lab.py", "server/signal_quality.py", "server/hospital.py",
            "tools/sqlite_recovery.py", "server/sw.js", "app/src/main/assets/index.html"}

def build(output):
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "archive", "--format=zip", "--output="+str(output),
                    "HEAD", *PATHS], check=True)
    verify(output)
    print("Verified direct deployment ZIP:", output)

def verify(output):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(output) as z:
            if z.testzip() is not None:
                raise RuntimeError("Corrupt ZIP")
            if not REQUIRED.issubset(z.namelist()):
                raise RuntimeError("Missing files: "+str(REQUIRED-set(z.namelist())))
            z.extractall(root)
        with socket.socket() as s:
            s.bind(("127.0.0.1",0))
            port = s.getsockname()[1]
        env = {k:v for k,v in os.environ.items()
               if not k.startswith(("VG_", "VITALGUARD_")) and k != "PYTHONPATH"}
        env.update(PORT=str(port), VITALGUARD_DB=str(root/"test.sqlite3"),
                   VG_HOSPITAL_DB=str(root/"hospital-test.sqlite3"),
                   VG_LIVE_SQLITE=str(root/"live-test.sqlite3"))
        with (root/"startup.log").open("w+") as log:
            proc = subprocess.Popen([sys.executable,"main.py"],cwd=root,env=env,
                                    stdout=log,stderr=subprocess.STDOUT)
            origin = "http://127.0.0.1:"+str(port)
            def get(path):
                with urllib.request.urlopen(origin+path,timeout=3) as response:
                    return response.read()
            try:
                for _ in range(60):
                    if proc.poll() is not None:
                        raise RuntimeError("Extracted app exited")
                    try:
                        health=json.loads(get("/api/health"))
                        assert health["storage"]=="sqlite"
                        break
                    except OSError:
                        time.sleep(.25)
                else:
                    raise RuntimeError("Extracted app failed to start")
                version=json.loads(get("/api/version"))
                assert version["version"]==VERSION, version
                assert {"synthetic_ecg_waveform","experimental_trend_lab","training_ward_management","judge_demo_mode","signal_quality_lab","patient_record_tracker","stability_recovery","sqlite_backup_tool"}.issubset(version["features"])
                for path, marker in [("/",b"VitalGuard"),("/live",b"VitalGuard"),
                    ("/hospital",b"VitalGuard"),("/telemetry",b"telemetry"),
                    ("/bench-gateway",b"ECG"),("/judge-demo",b"Judge Demo Mode"),("/quality-lab",b"Signal Integrity Lab"),("/manifest.webmanifest",b"VitalGuard"),
                    ("/sw.js",b"bench-gateway"),("/icons/icon-192.png",b"PNG")]:
                    assert marker.lower() in get(path).lower(), path
                assert b"Forest & Ivory" in get("/")
                assert b"v8-4-forest-ivory-stability" in get("/sw.js")
                assert b"recordSection" in get("/hospital")
                report = json.loads(get("/api/v1/quality-lab/demo/nominal"))
                assert report["method"] == "VG-DQ-1 deterministic integrity checks"
                assert report["status"] == "good" and report["sample_count"] == 12
                assert json.loads(get("/api/v1/quality-lab/demo/duplicate"))["status"] == "poor"
                try:
                    get("/api/v1/bench-gateway/devices")
                    raise AssertionError("Gateway should be disabled without keys")
                except urllib.error.HTTPError as exc:
                    assert exc.code==503, exc.code
                print("Extracted ZIP startup, API 8.4.0, 10 routes, theme, quality lab API, record tracker and disabled gateway verified.")
            except BaseException:
                log.seek(0)
                print(log.read(),file=sys.stderr)
                raise
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("zip")
    p.add_argument("--verify-only",action="store_true")
    a=p.parse_args()
    if a.verify_only:
        verify(a.zip)
    else:
        build(a.zip)
