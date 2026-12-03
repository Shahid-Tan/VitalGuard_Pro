"""Synthetic numeric/ECG adapter; never connects to patient equipment."""
import argparse
import getpass
import json
import math
import time
import urllib.request
from urllib.parse import urlsplit

def ecg_sample(t):
    phase=t % 0.8
    return round(sum(a*math.exp(-((phase-c)/w)**2) for a,c,w in
                     ((.12,.12,.035),(-.15,.29,.012),(1,.32,.014),(-.25,.35,.015),(.25,.52,.07))),5)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url",default="http://127.0.0.1:8080")
    p.add_argument("--device",default="bench-1")
    p.add_argument("--adapter",choices=["synthetic_ecg","synthetic_numeric"],default="synthetic_ecg")
    p.add_argument("--count",type=int,default=60)
    p.add_argument("--existing",action="store_true",help="Reuse an already registered, connected device; do not register or reset it")
    a=p.parse_args()
    u=urlsplit(a.url)
    if u.username or u.password or u.query or u.fragment or u.path not in ("","/") or not u.hostname or (u.scheme!="https" and not (u.scheme=="http" and u.hostname in ("localhost","127.0.0.1","::1"))):
        p.error("Use HTTPS or localhost HTTP")
    if not 1<=a.count<=3600:p.error("count must be 1–3600")
    import re
    if not re.fullmatch(r"bench-[0-9]{1,3}",a.device):p.error("Invalid device ID")
    key=getpass.getpass("Bench write key: ")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    opener=urllib.request.build_opener(NoRedirect())
    def post(path,body):
        req=urllib.request.Request(a.url.rstrip("/")+"/api/v1/bench-gateway"+path,json.dumps(body).encode(),{"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
        with opener.open(req,timeout=5) as response:return json.load(response)
    if not a.existing:
        post("/devices",dict(device_id=a.device,adapter=a.adapter))
    for i in range(a.count):
        now=int(time.time()*1000)
        body=dict(sequence=now,measured_at_ms=now)
        if a.adapter=="synthetic_ecg":
            body.update(sample_rate_hz=250,samples_mv=[ecg_sample(i+j/250) for j in range(250)])
            suffix="/ecg"
        else:
            body.update(hr=75+round(3*math.sin(i/8)),spo=98)
            suffix="/numeric"
        print(post("/devices/"+a.device+suffix,body),flush=True)
        time.sleep(1)

if __name__=="__main__":
    main()
