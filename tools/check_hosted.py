"""Read-only deployment acceptance check; does not send credentials or modify data."""
import argparse
import json
import urllib.request
from urllib.parse import urlsplit

def check(origin, expected):
    u=urlsplit(origin)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.path not in ("","/") or u.query or u.fragment:
        raise ValueError("Use an HTTPS origin without path or credentials")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    opener=urllib.request.build_opener(NoRedirect())
    def get(path):
        request=urllib.request.Request(origin.rstrip("/")+path,headers={"Cache-Control":"no-cache"})
        with opener.open(request,timeout=10) as response:
            return response.read(2_000_000)
    version=json.loads(get("/api/version"))
    if version.get("version")!=expected:
        raise RuntimeError("Expected "+expected+", received "+str(version.get("version")))
    if expected=="8.4.0" and not {"judge_demo_mode","signal_quality_lab","patient_record_tracker","stability_recovery","sqlite_backup_tool"}.issubset(version.get("features",[])):
        raise RuntimeError("Expected V8.4 features are absent")
    health=json.loads(get("/api/health"))
    if health.get("storage")!="sqlite":raise RuntimeError("Archive health check failed")
    for path,marker in [("/",b"VitalGuard"),("/live",b"VitalGuard"),("/hospital",b"VitalGuard"),("/telemetry",b"telemetry"),("/bench-gateway",b"ECG"),("/judge-demo",b"Judge Demo Mode"),("/quality-lab",b"Signal Integrity Lab")]:
        if marker.lower() not in get(path).lower():raise RuntimeError("Unexpected response: "+path)
        print("OK",path)
    print("Hosted version and basic routes verified; no authenticated or physical-device test performed.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url",default="https://vitalguard.wasmer.app")
    p.add_argument("--expect",default="8.4.0")
    a=p.parse_args()
    check(a.url,a.expect)
