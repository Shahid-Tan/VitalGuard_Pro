"""Optional local Ollama intent router. The LLM never writes medical answers or executes actions."""
import json
import os
import re
import urllib.request

INTENTS={"overview","bed","priority","help"}

def route(question):
    model=os.environ.get("VG_VITA_MODEL","").strip()
    if not model or not re.fullmatch(r"[a-zA-Z0-9_.:/-]{1,100}",model):
        return None
    payload={"model":model,"stream":False,"format":"json","options":{"temperature":0,"num_predict":50},
             "system":"Classify a fictional ICU dashboard question. Return only JSON with an intent: overview, bed, priority, or help; and optional integer bed from 1 to 100. Do not answer the question. No diagnoses, treatments, or actions.",
             "prompt":question[:500]}
    req=urllib.request.Request("http://127.0.0.1:11434/api/generate",data=json.dumps(payload).encode(),
                               headers={"Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=2) as r:
            response=json.loads(r.read(65536))
        obj=json.loads(response["response"])
        intent=obj.get("intent")
        bed=obj.get("bed")
        if intent not in INTENTS:return None
        if type(bed) is not int or not 1<=bed<=100:bed=None
        return {"intent":intent,"bed":bed}
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return None

def general_chat(question):
    """Explicit opt-in, separate non-clinical chat. No workspace tools or records."""
    model=os.environ.get("VG_VITA_GENERAL_MODEL","").strip()
    if not re.fullmatch(r"[a-zA-Z0-9_.:/-]{1,100}",model):return None
    payload={"model":model,"stream":False,"options":{"temperature":.4,"num_predict":160},
             "system":"You are Vita's separate general conversation mode for an educational software demo. Answer ordinary non-medical questions briefly and honestly. You have no patient records, access to tools or ability to take actions. Do not provide healthcare, medication, diet, clinical assessment or treatment advice. Do not claim to access the internet or live data.",
             "prompt":question[:500]}
    req=urllib.request.Request("http://127.0.0.1:11434/api/generate",data=json.dumps(payload).encode(),
                               headers={"Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=5) as r:
            result=json.loads(r.read(65536)).get("response")
        return result.strip()[:1200] if isinstance(result,str) and result.strip() else None
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return None
