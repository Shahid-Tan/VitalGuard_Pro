"""Independent synthetic bench sender. No real patient or clinical data."""
import argparse
import getpass
import json
import math
import time
import urllib.request
import urllib.error
from urllib.parse import urlsplit

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url",required=True,help="HTTPS server origin, or localhost HTTP for local tests")
    p.add_argument("--channel",type=int,default=1,choices=range(1,17))
    p.add_argument("--count",type=int,default=0,help="Stop after this many samples; 0 runs until Ctrl+C")
    a=p.parse_args()
    u=urlsplit(a.url)
    if u.username or u.password or u.query or u.fragment or u.path not in ("","/") or not u.hostname or (u.scheme!="https" and not (u.scheme=="http" and u.hostname in ("localhost","127.0.0.1","::1"))):
        p.error("Use an HTTPS origin or local HTTP origin")
    key=getpass.getpass("Private bench write key: ").strip()
    if len(key)!=64 or any(c not in "0123456789abcdef" for c in key):p.error("Invalid write key")
    url=a.url.rstrip("/")+"/api/v1/telemetry/sample"
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):return None
    opener=urllib.request.build_opener(NoRedirect())
    n=0
    while not a.count or n<a.count:
        now=int(time.time()*1000)
        sample=dict(channel=a.channel,sequence=now,measured_at_ms=now,hr=80+round(5*math.sin(n/7)),spo=98,sys=120+round(3*math.sin(n/9)),dia=78,temp=36.8,rr=16)
        req=urllib.request.Request(url,json.dumps(sample).encode(),{"Content-Type":"application/json","Authorization":"Bearer "+key},method="POST")
        try:
            with opener.open(req,timeout=4) as r: print("Synthetic test sample accepted:",r.status,"seq",now,flush=True)
        except urllib.error.HTTPError as e:
            print("Server rejected sample:",e.code,flush=True)
            if e.code in (401,403,404,409,422):return 1
        except OSError as e:
            print("Connection unavailable:",type(e).__name__,flush=True)
        n+=1
        time.sleep(1)
    return 0

if __name__=="__main__":
    try:raise SystemExit(main())
    except KeyboardInterrupt:pass
