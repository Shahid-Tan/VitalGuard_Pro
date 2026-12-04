"""Actual Chromium desktop/mobile synchronization smoke test."""
import subprocess
import sys
import time
import urllib.request
from playwright.sync_api import sync_playwright

server=subprocess.Popen([sys.executable,"-m","uvicorn","server.app:app","--host","127.0.0.1","--port","8765"],stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
try:
    for _ in range(80):
        try:
            urllib.request.urlopen("http://127.0.0.1:8765/api/health",timeout=1).close()
            break
        except OSError:
            time.sleep(.25)
    else:
        raise RuntimeError("Backend did not start")
    with sync_playwright() as p:
        browser=p.chromium.launch()
        desk=browser.new_context(viewport={"width":1440,"height":900}).new_page()
        mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True).new_page()
        errors=[]
        for page in (desk,mobile):
            page.on("pageerror",lambda err:errors.append(str(err)))
            page.goto("http://127.0.0.1:8765/live")
            page.locator("#key").fill("a"*64)
            page.locator("#join").click()
            page.wait_for_function("document.querySelector('#connection').textContent.includes('Connected')")
        desk.locator("#count").fill("14")
        desk.locator("#resize").click()
        mobile.wait_for_function("document.querySelectorAll('#beds .bed').length===14")
        desk.locator("#bed").select_option("4")
        desk.locator("#scenario").select_option("critical")
        desk.locator("#run").click()
        mobile.wait_for_function("document.querySelector('#alerts').textContent.includes('Bed 4')",timeout=15000)
        mobile.locator("#bed").select_option("4")
        mobile.locator("#vitaQuestion").fill("Why is Bed 4 flagged?")
        mobile.locator("#askVita").click()
        mobile.wait_for_function("document.querySelector('#vitaReply').textContent.includes('Bed 4')")
        desk.locator("#labLanguage").select_option("hi")
        desk.locator("#labAnalyze").click()
        desk.wait_for_function("document.querySelector('#labSummary').textContent.includes('सिमुलेशन')")
        assert "hr" in desk.locator("#labResult").inner_text()
        desk.locator("#handover").click()
        desk.wait_for_function("document.querySelector('#handoverResult').textContent.includes('priority')")
        mobile.wait_for_function("Number(document.querySelector(\"#clock\").textContent.match(/Tick (\\d+)/)?.[1]) >= 5")
        mobile.locator("#loadReplay").click()
        mobile.wait_for_function("document.querySelector('#replayResult').textContent.includes('Tick ')")
        # Edit a fictional patient and verify cross-client propagation.
        desk.locator("#careName").fill("Fictional Demo Alex")
        desk.locator("#careAge").fill("54")
        desk.locator("#careCondition").fill("Demo recorded history")
        desk.locator("#profileForm button").click()
        mobile.wait_for_function("document.querySelector('#careSchedule').textContent.includes('Fictional Demo Alex')")
        desk.locator("#taskLabel").fill("Training afternoon observation")
        desk.locator("#taskKind").select_option("routine")
        desk.locator("#taskDelay").fill("10")
        desk.locator("#taskSave").click()
        mobile.wait_for_function("document.querySelector('#careSchedule').textContent.includes('Training afternoon observation')")
        desk.locator("#speed").select_option("4")
        mobile.wait_for_function("document.querySelector('#careAlerts').textContent.includes('Training afternoon observation')",timeout=20000)
        row=mobile.locator("#careSchedule .alert").filter(has_text="Training afternoon observation")
        row.get_by_text("Record demo completion").click()
        desk.wait_for_function("!document.querySelector('#careAlerts').textContent.includes('Training afternoon observation')")
        # Explicit bed followed by a pronoun while the UI selection is another bed.
        mobile.locator("#bed").select_option("1")
        mobile.locator("#vitaQuestion").fill("Tell me about Bed 4")
        mobile.locator("#askVita").click()
        mobile.wait_for_function("document.querySelector('#vitaReply').textContent.includes('Fictional Demo Alex')")
        mobile.locator("#vitaQuestion").fill("When is her meal?")
        mobile.locator("#askVita").click()
        mobile.wait_for_function("document.querySelector('#vitaReply').textContent.includes('Fictional Demo Alex') && document.querySelector('#vitaReply').textContent.includes('Demo breakfast check')")
        # Exercise microphone -> request -> TTS -> restart using test doubles.
        voice=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True).new_page()
        voice.add_init_script("""(() => {
          window.testSpeechCount=0; window.testSpoken=[];
          class R { start(){const i=window.testSpeechCount++; if(i>=2)return;setTimeout(()=>{this.onstart?.();this.onresult?.({results:[[{transcript:i===0?'Tell me about Bed 4':'When is her meal?'}]]});this.onend?.()},40)} abort(){this.onend?.()} }
          Object.defineProperty(window,'SpeechRecognition',{value:R,configurable:true});
          Object.defineProperty(window,'speechSynthesis',{value:{cancel(){},speak(u){window.testSpoken.push(u.text);u.onstart?.();setTimeout(()=>u.onend?.(),20)}},configurable:true});
          Object.defineProperty(window,'SpeechSynthesisUtterance',{value:class {constructor(text){this.text=text}},configurable:true});
        })()""")
        voice.on("pageerror",lambda err:errors.append(str(err)))
        voice.goto("http://127.0.0.1:8765/live")
        voice.locator("#key").fill("a"*64)
        voice.locator("#join").click()
        voice.locator("#workspace").wait_for(state="visible")
        voice.locator("#vitaVoice").click()
        voice.wait_for_function("window.testSpoken.length===2",timeout=15000)
        assert "Fictional Demo Alex" in voice.evaluate("window.testSpoken[1]")
        assert "Demo breakfast check" in voice.evaluate("window.testSpoken[1]")
        voice.locator("#vitaStop").click()
        assert voice.locator("#vitaVoice").inner_text()=="Start voice conversation"
        assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),"Mobile layout overflow"
        # Bundled offline simulator: test the same HTML asset used in the APK.
        local=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True).new_page()
        local.on("pageerror",lambda err:errors.append(str(err)))
        local.goto("http://127.0.0.1:8765/")
        local.locator("#quickEntry").click()
        local.locator("#page [data-bed='1']").first.click()
        local.locator("#detailBody").wait_for(state="visible")
        assert "Meal, tablet & care timetable" in local.locator("#detailBody").inner_text()
        assert "Demo lunch check" in local.locator("#detailBody").inner_text()
        assert "Demo dinner check" in local.locator("#detailBody").inner_text()
        local.locator('[data-care-bed="1"]').click()
        assert local.locator("#localCareBed").input_value()=="1"
        local.locator("#lcName").fill("Offline Demo Alex")
        local.locator("#lcAge").fill("51")
        local.locator("#lcCondition").fill("Offline fictional history")
        local.locator("#localProfileForm button").click()
        local.locator("#lcLabel").fill("Offline check")
        local.locator("#lcKind").select_option("routine")
        local.locator("#lcDelay").fill("2")
        local.locator("#lcSave").click()
        local.wait_for_function("document.querySelector('#localCareAlerts').textContent.includes('Offline check')",timeout=15000)
        local.locator("#localCareSchedule .callout").filter(has_text="Offline check").get_by_text("Record demo completion").click()
        local.wait_for_function("!document.querySelector('#localCareAlerts').textContent.includes('Offline check')")
        local.wait_for_function("""async()=>{const record=await readDB();return record?.demo?.beds[0]?.name==='Offline Demo Alex' && record.demo.beds[0].care.some(t=>t.label==='Offline check'&&t.completed_tick!==null)}""")
        local.reload()
        local.locator("#quickEntry").click()
        local.locator('#page [data-go="patients:care"]').first.click()
        local.locator("#localCareBed").select_option("1")
        assert local.locator("#lcName").input_value()=="Offline Demo Alex"
        assert "COMPLETED" in local.locator("#localCareSchedule .callout").filter(has_text="Offline check").inner_text()
        # Use an isolated page with no socket, so a lower revision from a new run is deterministic.
        recovery=browser.new_page()
        recovery.on("pageerror",lambda err:errors.append(str(err)))
        recovery.goto("http://127.0.0.1:8765/live")
        recovery.evaluate("""() => { active=true; credential='b'.repeat(64); }""")
        state=recovery.request.post("http://127.0.0.1:8765/api/v1/live/join",headers={"Authorization":"Bearer "+"b"*64},data={}).json()
        recovery.evaluate("""s => { accept({...s,revision:100},sessionEpoch,'test'); accept({...s,revision:1},sessionEpoch,'test'); }""",state)
        assert recovery.evaluate("last.revision")==100
        recovery.evaluate("""s => accept({...s,run_id:'c'.repeat(32),revision:1},sessionEpoch,'test')""",state)
        assert recovery.evaluate("last.revision")==1
        attempts=[]
        def fail_twice(route):
            attempts.append(1)
            if len(attempts)<=2:
                route.abort()
            else:
                route.continue_()
        recovery.route("**/api/v1/live/state",fail_twice)
        recovery.evaluate("startPolling(sessionEpoch)")
        recovery.wait_for_function("document.querySelector('#connection').textContent.includes('Connection lost')")
        recovery.wait_for_function("document.querySelector('#connection').textContent.includes('Connected')",timeout=15000)
        assert len(attempts)>=3
        recovery.close()
        assert not errors,errors
        browser.close()
    print("Desktop/mobile Chromium connected care, voice-loop test doubles, offline care persistence, replay and handover passed.")
finally:
    server.terminate()
    server.wait(timeout=10)
