#!/usr/bin/env python3
"""Real first-dungeon-entry QA in isolated iPhone-like WebKit/Chromium contexts.
Requires qa_home.py beside this file. Serve the actual release bundle first.
Example: python3 qa_mobile_3d.py --url http://127.0.0.1:8765/ --out qa-output/mobile3d
Install: pip install playwright; python -m playwright install --with-deps webkit chromium
The saved home fixture comes from actual UI recruitment. No mock GL/scene/state,
no overrides to game or renderer, no 2D fallback, no existing user saves.
Linux WebKit is an iPhone-oriented approximation, not on-device iOS Safari.
"""
import argparse
import json
import os
import re
import sys
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
import qa_home as home

SNAPSHOT = """() => {
  const c=document.querySelector('#field-viewport .field-3d-canvas');
  const f=document.getElementById('field'),l=document.getElementById('kotama-3d-loading');
  const stat=l?.querySelector('[data-loading-stage]'),rec=l?.querySelector('[data-loading-recovery]');
  const visible=e=>!!e&&!e.hidden&&e.getClientRects().length>0&&getComputedStyle(e).visibility!=='hidden'&&getComputedStyle(e).display!=='none';
  let active=false,renderInfo=null,stats=null,timing=null,apiError=null;
  try { active=!!window.KotamaField3D?.active?.();
    renderInfo=window.KotamaField3D?.renderInfo?.()??null;
    stats=window.KotamaField3D?.stats?.()??null;
    timing=window.KotamaField3D?.loadingTiming?.()??null;
  }catch(e){apiError=String(e)}
  const r=c?.getBoundingClientRect();
  return {
    screen:document.body.dataset.screen||null,cover:document.body.hasAttribute('data-first-field-cover'),
    firstIntro:document.body.hasAttribute('data-first-field-intro'),
    fieldDialog:visible(document.getElementById('field-dialog')),
    floorStory:visible(document.getElementById('story-event')),
    loadingHidden:!!l?.hidden,loadingVisible:visible(l),loadingStage:stat?.textContent||null,
    recovery:!!rec&&!rec.hidden,loaderProgress:l?.querySelector('progress')?.value??null,
    apiPresent:!!window.KotamaField3D,active,renderInfo,stats,timing,apiError,
    is3d:!!f?.classList.contains('is-3d'),canvas:!!c,canvasVisible:visible(c),
    canvasSize:c?[c.width,c.height]:null,canvasDisplaySize:r?[r.width,r.height]:null,
    map2dVisible:visible(document.getElementById('field-map')),
    fieldHint:document.getElementById('field-hint')?.textContent||null,
    label:document.getElementById('field-area-name')?.textContent||null,
    fieldArea:f?.dataset.area,theme:f?.dataset.theme,
    viewport:[innerWidth,innerHeight],touch:navigator.maxTouchPoints,
    userAgent:navigator.userAgent
  }
}"""

def diag(page):
    return page.evaluate(SNAPSHOT)

def good(d):
    stats=d["stats"] or d["renderInfo"] or {}
    return bool(d["screen"]=="field" and not d["cover"] and d["loadingHidden"] and
        d["apiPresent"] and d["active"] and d["is3d"] and d["canvasVisible"] and
        d["canvasSize"] and min(d["canvasSize"])>0 and d["canvasDisplaySize"] and
        min(d["canvasDisplaySize"])>0 and (stats.get("calls") or 0)>0 and
        (stats.get("triangles") or 0)>0 and not d["map2dVisible"])

def attach_diagnostics(page, result):
    result.setdefault("console",[])
    result.setdefault("page_errors",[])
    result.setdefault("request_failed",[])
    result.setdefault("http_errors",[])
    page.on("console",lambda m:result["console"].append({
        "type":m.type,"text":m.text,"location":m.location,
    }) if m.type in ("error","warning","warn","log") and len(result["console"])<1000 else None)
    page.on("pageerror",lambda e:result["page_errors"].append(str(e)))
    page.on("requestfailed",lambda r:result["request_failed"].append({
        "url":r.url,"type":r.resource_type,"failure":r.failure}))
    page.on("response",lambda r:result["http_errors"].append({
        "status":r.status,"url":r.url,"type":r.request.resource_type
    }) if r.status>=400 else None)
    page.on("crash",lambda _:result.update({"page_crashed":True}))

def launch(p,engine):
    if engine=="webkit":
        executable=os.getenv("PLAYWRIGHT_WEBKIT_EXECUTABLE")
        args={"headless":True}
        if executable:args["executable_path"]=executable
        return p.webkit.launch(**args)
    options={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]}
    executable=os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
    if executable:options["executable_path"]=executable
    return p.chromium.launch(**options)

def get_fixture(p,args,out):
    """Build one real, test-only save in a fresh desktop browser, before entry."""
    report={"checks":[]}
    errors=[]
    for engine in ("chromium","webkit"):
        browser=page=None
        try:
            browser=launch(p,engine)
            context=browser.new_context(viewport={"width":1366,"height":768},locale="ja-JP",device_scale_factor=1)
            page=context.new_page();page.set_default_timeout(12000)
            attach_diagnostics(page,report)
            home.ARGS=SimpleNamespace(url=args.url)
            home.create_party_via_real_ui(page,out,report)
            if not home.normal_home(page):
                raise RuntimeError("The real new-game UI did not reach normal home.")
            # read-only verification of the game's own auto-save; no injection.
            if not page.evaluate("()=>!!localStorage.getItem('fantasyRpgSave')"):
                raise RuntimeError("Fresh game did not create an actual auto-save.")
            home.shoot(page,out,"fixture-home.png")
            fixture=context.storage_state()
            report["fixture_engine"]=engine
            report["passed"]=True
            (out/"fixture-results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
            return fixture
        except Exception as e:
            errors.append({"engine":engine,"error":str(e),"traceback":traceback.format_exc()})
            if page:
                try:
                    report["failure_state"]=home.state(page)
                    home.shoot(page,out,f"fixture-failure-{engine}.png")
                except Exception:
                    pass
        finally:
            if browser:browser.close()
    report["passed"]=False;report["errors"]=errors
    (out/"fixture-results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    raise RuntimeError("Unable to create genuine UI save in either browser: "+str(errors))

def restore_home(page,args,out):
    page.goto(args.url,wait_until="domcontentloaded",timeout=90000)
    page.locator("#opening-start").wait_for(state="attached",timeout=45000)
    page.wait_for_timeout(1400)
    home.skip_movies(page)
    home.click(page,"#opening-start",timeout=30000)
    home.wait_screen(page,"start-select")
    home.click(page,"#opening-save-list [data-opening-slot='0']")
    home.wait_screen(page,"home",timeout=30000)
    if not home.normal_home(page):
        raise RuntimeError(f"Restored test save did not open ordinary home: {home.state(page)}")
    home.shoot(page,out,"mobile-home.png")

def advance_first_entry(page,out,result,timeout):
    # Genuine touch-like dispatch in a has_touch browser context. User's reports
    # describe loading after the guard conversation; advance only visible dialogue.
    try:
        page.locator("#start-button").tap(timeout=12000)
    except PWTimeout:
        home.click(page,"#start-button")
    home.wait_screen(page,"field",timeout=30000)
    initial=diag(page)
    result["entry_initial"]=initial
    home.shoot(page,out,"first-entry.png")
    log=result.setdefault("loading_timeline",[])
    started=time.monotonic(); deadline=started+timeout
    last=None;advance_count=0;good_since=None;seen_loader=False;uncovered_failure_since=None
    while time.monotonic()<deadline and advance_count<240:
        d=diag(page)
        seen_loader |= d["loadingVisible"] or not d["loadingHidden"]
        summary={k:d[k] for k in ("screen","cover","fieldDialog","floorStory","loadingHidden",
                    "loadingStage","recovery","active","is3d","canvasVisible","loaderProgress")}
        if summary!=last:
            log.append({"seconds":round(time.monotonic()-started,1),**summary})
            print(json.dumps(log[-1],ensure_ascii=False),flush=True)
            last=summary
        if d["screen"]!="field":
            raise RuntimeError("Field unexpectedly closed or returned to title/home.")
        if d["recovery"] and not d["cover"] and not d["loadingHidden"] and re.search("失敗|初期化できません|利用できません|停止しました|3Dプログラム",d["loadingStage"] or ""):
            # Do not click recovery, retry, home, or toggle 2D. The failure
            # itself is evidence and should be retained with console traces.
            if uncovered_failure_since is None: uncovered_failure_since=time.monotonic()
            if time.monotonic()-uncovered_failure_since>2:
                result["final"]=d
                raise RuntimeError("Real 3D load failed: "+str(d["loadingStage"]))
        else: uncovered_failure_since=None
        if good(d):
            if good_since is None:
                good_since=time.monotonic()
                home.shoot(page,out,"rendered-first-frame.png")
            if time.monotonic()-good_since>2 and not d["firstIntro"] and not d["fieldDialog"] and not d["floorStory"]:
                result["final"]=d
                result["loader_seen"]=seen_loader
                result["advance_count"]=advance_count
                home.shoot(page,out,"rendered-3d-map.png")
                return
        else:
            good_since=None
        # Initial dialogue is deliberately non-skippable while typing, so wait
        # for the real in-game indicator before physically tapping its body.
        if d["fieldDialog"] and home.visible(page,"#field-dialog .field-dialog-next"):
            try:
                page.locator("#field-dialog .field-dialog-body").tap(timeout=1800)
                advance_count+=1
            except PWTimeout:
                # An on-screen advance button is also supported by the game.
                try:
                    page.locator("#field-action").tap(timeout=1800)
                    advance_count+=1
                except PWTimeout:pass
            page.wait_for_timeout(350)
            continue
        # Unexpected game choice must remain honest, not assume a result.
        if home.visible(page,"#field-dialog .field-dialog-choices"):
            raise RuntimeError("Unexpected dialogue choice; screenshot preserved for QA review.")
        # The floor-name intro is automatically timed, not bypassed.
        page.wait_for_timeout(380)
    result["final"]=diag(page);result["advance_count"]=advance_count
    raise RuntimeError("Timed out waiting for a rendered, operable 3D dungeon (not merely field screen).")

def engine_run(p,engine,args,out,fixture):
    out.mkdir(parents=True,exist_ok=True)
    result={"engine":engine,"actual_ios_device":False,"viewport_requested":[844,390],"passed":False,
            "isolated_fixture":True}
    browser=page=None
    try:
        browser=launch(p,engine)
        if engine=="webkit":
            # Playwright's iPhone 13 landscape profile has an iOS WebKit UA,
            # touch, DPR 3, and 844x390 CSS viewport.
            device=dict(p.devices.get("iPhone 13 landscape",p.devices["iPhone 13"]))
            device.pop("default_browser_type",None)
            device.update(viewport={"width":844,"height":390},screen={"width":844,"height":390})
        else:
            # Chromium's genuine engine/UA, same viewport and touch/DPR stress.
            device={"is_mobile":True,"has_touch":True,"device_scale_factor":3,"viewport":{"width":844,"height":390},"screen":{"width":844,"height":390}}
        context=browser.new_context(**device,locale="ja-JP",storage_state=fixture)
        page=context.new_page();page.set_default_timeout(12000)
        attach_diagnostics(page,result)
        restore_home(page,args,out)
        advance_first_entry(page,out,result,args.timeout)
        result["passed"]=True
    except Exception as e:
        result["error"]=str(e);result["traceback"]=traceback.format_exc()
        print(result["traceback"],file=sys.stderr,flush=True)
        if page:
            try: result["failure_state"]=diag(page)
            except Exception as ex:result["failure_diagnostic_error"]=str(ex)
            try:home.shoot(page,out,"failure.png")
            except Exception as ex:result["failure_screenshot_error"]=str(ex)
            try:result["visible_text"]=page.locator("body").inner_text(timeout=4000)[:10000]
            except Exception:pass
    finally:
        (out/"results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
        if browser:browser.close()
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url",default="http://127.0.0.1:8765/")
    parser.add_argument("--out",default="qa-output/mobile3d")
    parser.add_argument("--engine",choices=["both","webkit","chromium"],default="both")
    parser.add_argument("--timeout",type=int,default=280,help="Seconds per actual map entry after home fixture is ready")
    args=parser.parse_args()
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    summary={"url":args.url,"passed":False,"runs":[],"limitations":"Emulated iPhone viewport/UA/WebKit on Linux; physical iOS device not verified."}
    with sync_playwright() as p:
        try:
            fixture=get_fixture(p,args,out)
            for engine in (["webkit","chromium"] if args.engine=="both" else [args.engine]):
                result=engine_run(p,engine,args,out/engine,fixture)
                summary["runs"].append({"engine":engine,"passed":result["passed"],
                  "error":result.get("error"),"result":f"{engine}/results.json"})
            summary["passed"]=all(r["passed"] for r in summary["runs"])
        except Exception as e:
            summary["fatal"]=str(e);summary["traceback"]=traceback.format_exc()
            print(summary["traceback"],file=sys.stderr,flush=True)
        finally:
            (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Mobile 3D QA "+("PASSED" if summary["passed"] else "FAILED")+"; evidence: "+str(out),flush=True)
    return 0 if summary["passed"] else 1

if __name__=="__main__":
    sys.exit(main())
