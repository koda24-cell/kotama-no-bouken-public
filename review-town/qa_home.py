#!/usr/bin/env python3
"""Isolated, real UI smoke/visual QA for the Kotama public game.

Serve the release bundle first, e.g. python3 -m http.server 8765 --directory public.
Install Python Playwright + Chromium (or set PLAYWRIGHT_CHROMIUM_EXECUTABLE).
python3 qa_home.py --url http://127.0.0.1:8765/ --out qa-output
No injected save data, direct state changes, mock screens, or game edits.
"""
import argparse
import json
import os
import re
import sys
import time
import traceback
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout, Error as PlaywrightError

VIEWPORTS = [(1366,768),(1363,936),(844,390),(390,844)]
ROLES = ["騎士","武士","魔術師","治癒士"]
HOME = "#home"
NAV = "#home-service-menu button"
GUILD = f"{NAV}[data-screen='guild']"
ASSOC = f"{NAV}[data-screen='association']"
CTA = "#start-button"
PARTY = "#home-party .home-poster-member"

def visible(page, selector):
    try:
        return page.locator(selector).first.is_visible()
    except Exception:
        return False

def state(page):
    return page.evaluate("""() => ({
        screen:document.body.dataset.screen||document.querySelector('.screen.active')?.id,
        intro:document.body.dataset.townIntro||null,
        dialogs:[...document.querySelectorAll('dialog[open]')].map(x=>x.id||x.className),
        event:!!document.querySelector('#story-event:not([hidden])')
    })""")

def wait_screen(page, screen, timeout=18000):
    page.wait_for_function("(screen)=>document.body.dataset.screen===screen || document.getElementById(screen)?.classList.contains('active')",arg=screen,timeout=timeout)
    page.wait_for_timeout(300)

def click(page, selector, timeout=12000):
    node=page.locator(selector).first
    node.wait_for(state="visible",timeout=timeout)
    node.click(timeout=timeout)
    page.wait_for_timeout(230)

def role_button(page, name, exact=True, timeout=12000, scope=None):
    node=(scope if scope is not None else page).get_by_role("button",name=name,exact=exact).first
    node.wait_for(state="visible",timeout=timeout)
    node.click(timeout=timeout)
    page.wait_for_timeout(270)

def settle(page, ms=450):
    try:
        page.evaluate("() => Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,1800))])")
    except Exception:
        pass
    page.wait_for_timeout(ms)

def shoot(page,out,name,**kwargs):
    settle(page)
    page.screenshot(path=str(out/name), timeout=30000,**kwargs)

def note(results, name, value=True, **details):
    result={"name":name,"passed":bool(value),**details}
    results["checks"].append(result)
    print(("PASS " if value else "FAIL ")+name+(f" | {details}" if details else ""),flush=True)
    return value

def normal_home(page):
    s=state(page)
    return s["screen"]=="home" and not s["intro"] and not s["event"] and not s["dialogs"]

def skip_movies(page):
    if visible(page,"#opening-movie-dialog[open] #opening-movie-close"):
        click(page,"#opening-movie-dialog[open] #opening-movie-close")
        return True
    return False

def advance_story(page, done, timeout=100, max_clicks=160):
    end=time.monotonic()+timeout
    clicks=0
    while time.monotonic()<end and clicks<max_clicks:
        if done(): return
        if skip_movies(page):
            continue
        if visible(page,"#town-intro-next"):
            try:
                click(page,"#town-intro-next",timeout=2500)
                clicks+=1
            except PWTimeout:
                pass
        elif visible(page,"#town-intro-retry"):
            raise RuntimeError("Intro progress could not be persisted; retry button appeared.")
        else:
            page.wait_for_timeout(300)
    if not done():
        raise RuntimeError(f"Intro did not advance after {clicks} clicks: {state(page)}")

def register_profile(page):
    dlg=page.locator(".fg-registration-dialog[open]").first
    role_button(page,"カラー設定へ進む",scope=dlg)
    role_button(page,"性格を選ぶへ進む",scope=dlg)
    role_button(page,"仲間として登録（変更不可）",scope=dlg)
    page.wait_for_timeout(650)

def create_party_via_real_ui(page, out, results):
    page.goto(ARGS.url,wait_until="domcontentloaded",timeout=90000)
    page.locator("#opening-start").wait_for(state="attached",timeout=45000)
    # Leave enough time for a dialog opened asynchronously on load. We skip only
    # this isolated test's introductory videos, never the normal game's auto-open.
    page.wait_for_timeout(1400)
    note(results,"title screen available",state(page)["screen"]=="opening",screen=state(page))
    results["opening_skip_observed"]=skip_movies(page)
    # If video is blocked or finishes before the check, title remains playable.
    click(page,"#opening-start",timeout=30000)
    wait_screen(page,"start-select")
    click(page,"#opening-new")
    try:
        page.locator("#save-confirm-dialog [data-save-confirm]").wait_for(state="visible",timeout=5000)
        click(page,"#save-confirm-dialog [data-save-confirm]")
    except PWTimeout:
        try:
            page.get_by_role("button",name="新規作成",exact=True).click(timeout=3000)
        except PWTimeout:
            pass
    except PlaywrightError as e:
        # navigation may destroy click's execution context after accepting
        if "navigation" not in str(e).lower() and "context" not in str(e).lower(): raise
    # New game may reload page; do not read a user/real save.
    page.wait_for_function("()=>['home','formation'].includes(document.body?.dataset.screen)||document.querySelector('#home.active,#formation.active')",timeout=60000)
    page.wait_for_timeout(800)
    skip_movies(page)
    note(results,"intro entered",bool(state(page)["intro"]),screen=state(page))
    if state(page)["screen"]=="home": shoot(page,out,"intro-arrival.png")
    advance_story(page, lambda: state(page)["screen"]=="formation")
    wait_screen(page,"formation")
    shoot(page,out,"intro-recruitment.png")
    for index,name in enumerate(ROLES):
        print("Recruiting "+name,flush=True)
        # Roster button enters the game's actual job chooser.
        roster=page.locator("#character-roster")
        try:
            role_button(page,name+" 選ぶ",scope=roster,timeout=5000)
        except PWTimeout:
            options=roster.get_by_role("button",name=re.compile(name))
            if options.count() and options.first.is_visible():
                options.first.click(timeout=10000)
            else:
                role_id=["knight","samurai","mage","healer"][index]
                click(page,f"#character-roster [data-toggle-character='{role_id}']")
        dlg=page.locator(".fg-registration-dialog[open]").first
        dlg.wait_for(state="visible",timeout=12000)
        # Some screens launch profile directly instead of a role-selection list.
        chooser=dlg.locator(".fg-job-card").filter(has_text=name)
        if chooser.count():
            chooser.first.click(timeout=10000)
            page.wait_for_timeout(400)
        register_profile(page)
    click(page,"#formation-done")
    dlg=page.locator(".fg-registration-dialog[open]").first
    # Existing original recruit UI sometimes asks for Kotama profile in addition.
    for _ in range(5):
        if visible(page,".fg-registration-dialog[open] #story-team-name"):
            break
        if dlg.get_by_role("button",name="カラー設定へ進む",exact=True).count():
            register_profile(page)
            continue
        if dlg.get_by_role("button",name="隊名を確定（変更不可）",exact=True).count(): break
        page.wait_for_timeout(400)
    role_button(page,"隊名を確定（変更不可）",exact=True,timeout=15000)
    advance_story(page,lambda: normal_home(page),timeout=120)
    wait_screen(page,"home")
    note(results,"post-intro normal home via UI",normal_home(page),screen=state(page))

MEASURE = """() => {
    let visible = e => !!e && e.getClientRects().length > 0 &&
       getComputedStyle(e).visibility !== "hidden" && getComputedStyle(e).display!=="none";
    let rect=e=>{let r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom}};
    let all = [
      ...document.querySelectorAll('#home .home-title-block, #home-service-menu button, #home-chapter-number, #home-chapter-name, #home-chapter-progress, #home #start-button'),
      ...document.querySelectorAll('#home-party .home-poster-member')
    ].filter(visible);
    const group=e=>e.matches('.home-poster-member')?'party':e.matches('#home-service-menu button')?'nav':e.matches('#home-chapter-number,#home-chapter-name,#home-chapter-progress')?'chapter':e.matches('#start-button')?'cta':'title';
    const nodes=all.map((e,i)=>({i,label:e.id||e.dataset.screen||e.textContent.trim().replace(/\\s+/g,' ').slice(0,60),group:group(e),rect:rect(e),
      hit:!!(function(){let r=e.getBoundingClientRect();let top=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return top&&(e===top||e.contains(top)||top.contains(e))})(),
      inert:!!e.closest('[inert]'),disabled:e.disabled===true,clip:e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).overflowX!=='visible'}));
    const pairs=[];
    for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){
       const a=nodes[i],b=nodes[j],A=a.rect,B=b.rect,w=Math.min(A.right,B.right)-Math.max(A.x,B.x),h=Math.min(A.bottom,B.bottom)-Math.max(A.y,B.y);
       if(w>4&&h>4&&w*h>Math.min(A.w*A.h,B.w*B.h)*0.06) pairs.push({a:a.label,b:b.label,w,h});
    }
    const el=document.querySelector('#home');
    return {viewport:[innerWidth,innerHeight],scroll:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],home:rect(el),nodes,overlaps:pairs,
       chapterVisible:visible(document.querySelector('#home .home-chapter')),
       partyCount:document.querySelectorAll('#home-party .home-poster-member').length,
       portraitsHidden:getComputedStyle(document.querySelector('#home-party .home-featured-party')||el).display === 'none',
       icons:[...document.querySelectorAll('#home-party .home-poster-member .character-art')].map(x=>({
          rect:rect(x),before:getComputedStyle(x,'::before').content,
          beforeBackground:getComputedStyle(x,'::before').backgroundImage,
          beforeMask:getComputedStyle(x,'::before').maskImage,
          after:getComputedStyle(x,'::after').content, text:x.textContent.trim().slice(0,40),
          image:!!x.querySelector('img,svg'),background:getComputedStyle(x).backgroundImage,
          mask:getComputedStyle(x).maskImage,display:getComputedStyle(x).display
       })),
       background:getComputedStyle(document.querySelector('#home .home-poster-background')||el).backgroundImage
    };
}"""

def inspect_layout(page,out,results,w,h):
    page.set_viewport_size({"width":w,"height":h})
    page.mouse.move(0,0)
    page.evaluate("window.scrollTo(0,0)")
    shoot(page,out,f"home-{w}x{h}.png")
    m=page.evaluate(MEASURE)
    results.setdefault("viewports",[]).append(m)
    dim=f"{w}x{h}"
    note(results,f"{dim}: expected 4 navigation buttons",sum(x["group"]=="nav" for x in m["nodes"])==4)
    note(results,f"{dim}: dungeon button visible and actionable",any(x["group"]=="cta" and not x["inert"] and not x["disabled"] and x["hit"] for x in m["nodes"]))
    note(results,f"{dim}: chapter details visible",m["chapterVisible"] and sum(x["group"]=="chapter" for x in m["nodes"])==3)
    note(results,f"{dim}: five party members",m["partyCount"]==5)
    note(results,f"{dim}: original standing art hidden on normal home",m["portraitsHidden"])
    note(results,f"{dim}: five visible role icons",len(m["icons"])==5 and all(x["display"]!="none" and x["rect"]["w"]>0 and x["rect"]["h"]>0 and (x["before"] not in ("normal","none") or x["beforeBackground"]!="none" or x["beforeMask"]!="none" or x["after"] not in ("normal","none") or x["image"] or x["background"]!="none" or x["mask"]!="none" or bool(x["text"])) for x in m["icons"]))
    note(results,f"{dim}: no horizontal overflow",m["scroll"][0]<=w+2,scroll=m["scroll"])
    note(results,f"{dim}: no primary UI overlap",not m["overlaps"],pairs=m["overlaps"])
    # Portrait may be intentionally scrollable. Desktop/landscape should fit.
    critical=[x["label"] for x in m["nodes"] if x["rect"]["x"]<-3 or x["rect"]["right"]>w+3 or x["rect"]["y"]<-3 or (w>=h and x["rect"]["bottom"]>h+3)]
    note(results,f"{dim}: important controls within layout",not critical,outside=critical)
    if h>w and m["scroll"][1]>h+2:
        page.screenshot(path=str(out/f"home-{w}x{h}-full.png"),full_page=True,timeout=30000)

STYLE="""(e) => {
  let pick = s=>({background:s.backgroundImage,backgroundColor:s.backgroundColor,shadow:s.boxShadow,
    filter:s.filter,color:s.color,border:s.borderColor,opacity:s.opacity,
    animationName:s.animationName,animationDuration:s.animationDuration});
  return {element:pick(getComputedStyle(e)),before:pick(getComputedStyle(e,'::before')),
    after:pick(getComputedStyle(e,'::after')),hover:e.matches(':hover'),focus:e.matches(':focus-visible')};
}"""

def appearance(style):
    return {k:{a:v for a,v in style[k].items() if a not in ("animationName","animationDuration")} for k in ("element","before","after")}

def hover_and_motion(page,out,results):
    page.set_viewport_size({"width":1366,"height":768})
    page.mouse.move(0,0)
    page.wait_for_timeout(500)
    def snapshot(): return {"guild":page.locator(GUILD).evaluate(STYLE),"association":page.locator(ASSOC).evaluate(STYLE),"town":page.locator("#town-entry-button").evaluate(STYLE)}
    idle=snapshot()
    page.locator(GUILD).hover(); page.wait_for_timeout(700)
    guild_hover=snapshot(); shoot(page,out,"home-hover-guild.png")
    page.locator(ASSOC).hover(); page.wait_for_timeout(700)
    assoc_hover=snapshot(); shoot(page,out,"home-hover-association.png")
    results["hover"]={"idle":idle,"guild":guild_hover,"association":assoc_hover}
    note(results,"association actually hovered",assoc_hover["association"]["hover"] and not assoc_hover["guild"]["hover"])
    note(results,"association hover changes visual treatment",appearance(assoc_hover["association"])!=appearance(idle["association"]))
    # Compare actual active accent/shadow with an ordinary unhovered peer.
    # Role-specific icon masks are deliberately absent from this comparison.
    ga=assoc_hover["guild"]; ta=assoc_hover["town"]
    note(results,"guild loses highlight on association hover",
         appearance(guild_hover["guild"])!=appearance(ga)
         and ga["after"]["opacity"]==ta["after"]["opacity"]
         and ga["element"]["shadow"]==ta["element"]["shadow"]
         and ga["element"]["background"]==ta["element"]["background"])
    page.mouse.move(0,0)
    page.emulate_media(reduced_motion="reduce")
    page.wait_for_timeout(550)
    motion=page.locator(CTA).evaluate(STYLE)
    ornament=page.locator("#home .home-actions").evaluate(STYLE)
    results["reduced_motion"]={"button":motion,"outer_ornament":ornament}
    note(results,"prefers-reduced-motion emulation active",page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches"))
    def anim_disabled(s):
        return all(part.strip()=="none" for part in s["animationName"].split(",")) or all(float(part.strip().rstrip("s") or 0)==0 for part in s["animationDuration"].split(","))
    note(results,"CTA and its generated decoration stop animation in reduce mode",all(anim_disabled(motion[k]) and anim_disabled(ornament[k]) for k in ("element","before","after")))
    shoot(page,out,"home-reduced-motion.png")
    page.emulate_media(reduced_motion="no-preference")

def finish_npc_greeting(page):
    """Use the actual greeting's controls, never forced dialog closure.

    facility-scene.js automatically opens the Serina dialogue 450ms after
    entering guild. This modal temporarily conceals the facility menu.
    """
    dlg=page.locator("#npc-talk-dialog")
    # Leave time for the delayed greeting trigger and travel animation.
    page.wait_for_timeout(900)
    if not dlg.evaluate("e=>e.open"):
        return False
    for _ in range(8):
        if not dlg.evaluate("e=>e.open"):
            return True
        nxt=dlg.locator("[data-npc-next]")
        close=dlg.locator("[data-npc-close]")
        if nxt.is_visible():
            nxt.click(timeout=7000)
        elif close.is_visible():
            close.click(timeout=7000)
        else:
            # Standard Escape is the browser-supported dialog close action.
            page.keyboard.press("Escape")
        page.wait_for_timeout(320)
    dlg.wait_for(state="hidden",timeout=5000)
    return True

def return_home(page):
    if state(page)["screen"]=="town":
        click(page,"#town-service-menu button[data-screen='home']")
    wait_screen(page,"home")

def destination_checks(page,out,results):
    # Open/close status, then navigate real destination buttons.
    try:
        click(page,"#home-service-menu button:last-child")
        page.locator("#field-inventory-dialog[open]").wait_for(state="visible",timeout=10000)
        shoot(page,out,"destination-status.png")
        note(results,"status button opens actual inventory/status dialog")
        dlg=page.locator("#field-inventory-dialog[open]")
        # A real close button is preferred; Escape is browser dialog dismissal.
        close=dlg.locator("#field-return-to-exploration")
        if close.count(): close.click(timeout=7000)
        else: page.keyboard.press("Escape")
        dlg.wait_for(state="hidden",timeout=10000)
    except Exception as e:
        note(results,"status button opens/closes actual dialog",False,error=str(e))
        if visible(page,"#field-inventory-dialog[open]"):
            page.keyboard.press("Escape")
    try:
        click(page,"#town-entry-button"); wait_screen(page,"town")
        shoot(page,out,"destination-town.png")
        note(results,"town navigation enters actual town")
        return_home(page)
    except Exception as e: note(results,"town navigation",False,error=str(e))
    for target,selector in [("guild",GUILD),("association",ASSOC)]:
        try:
            click(page,selector)
            wait_screen(page,target)
            shoot(page,out,f"destination-{target}.png")
            note(results,f"{target} navigation enters actual destination")
            greeting=finish_npc_greeting(page)
            if greeting:
                note(results,f"{target} automatic NPC greeting dismissed through real controls")
                shoot(page,out,f"destination-{target}-after-greeting.png")
            selector_back=("#guild-service-menu button[data-screen='town']" if target=="guild"
                           else "#association .town-room-heading button[data-screen='town']")
            click(page,selector_back,timeout=12000)
            wait_screen(page,"town")
            return_home(page)
            note(results,f"{target} returns to actual normal home",normal_home(page),screen=state(page))
        except Exception as e:
            note(results,f"{target} navigation and return",False,error=str(e),screen=state(page))
            try:shoot(page,out,f"destination-{target}-failure.png")
            except Exception:pass
    try:
        click(page,CTA)
        wait_screen(page,"field",timeout=30000)
        note(results,"dungeon CTA enters actual field")
        shoot(page,out,"destination-dungeon.png")
    except Exception as e: note(results,"dungeon CTA enters actual field",False,error=str(e),screen=state(page))

def main():
    global ARGS
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url",default="http://127.0.0.1:8765/")
    parser.add_argument("--out",default="qa-output")
    ARGS=parser.parse_args()
    out=Path(ARGS.out);out.mkdir(parents=True,exist_ok=True)
    results={"url":ARGS.url,"checks":[],"page_errors":[],"console_errors":[],"failed_requests":[]}
    with sync_playwright() as p:
        browser=None;page=None
        try:
            options={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage"]}
            executable=os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
            if executable: options["executable_path"]=executable
            browser=p.chromium.launch(**options)
            context=browser.new_context(viewport={"width":1366,"height":768},locale="ja-JP",device_scale_factor=1,ignore_https_errors=False)
            page=context.new_page()
            page.set_default_timeout(12000)
            page.on("pageerror",lambda e:results["page_errors"].append(str(e)))
            page.on("console",lambda m:results["console_errors"].append(m.text) if m.type=="error" else None)
            page.on("requestfailed",lambda req:results["failed_requests"].append({"url":req.url,"failure":req.failure}))
            create_party_via_real_ui(page,out,results)
            for w,h in VIEWPORTS: inspect_layout(page,out,results,w,h)
            hover_and_motion(page,out,results)
            destination_checks(page,out,results)
        except Exception as e:
            results["fatal"]=str(e)
            results["traceback"]=traceback.format_exc()
            print(results["traceback"],file=sys.stderr,flush=True)
            if page:
                try:
                    results["failure_state"]=state(page)
                    results["failure_visible_text"]=page.locator("body").inner_text(timeout=5000)[:12000]
                    shoot(page,out,"failure.png")
                except Exception as capture_error:
                    results["failure_capture_error"]=str(capture_error)
        finally:
            results["passed"]=not results.get("fatal") and all(c["passed"] for c in results["checks"])
            (out/"results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
            if browser: browser.close()
    print("QA "+("PASSED" if results["passed"] else "FAILED")+"; evidence: "+str(out),flush=True)
    return 0 if results["passed"] else 1

if __name__=="__main__":
    sys.exit(main())
