"""Browser regression for the real released inn/workshop and facility UI.
Usage in existing Pages job: python tools/qa_inn_20261231.py
Requires playwright Chromium and a server at http://127.0.0.1:8765/.
Optional --root starts a server over an unpacked bundle (for local QA).
"""
import argparse
import functools
import http.server
import json
import os
import threading
import time
import traceback
from pathlib import Path

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("--root", type=Path)
parser.add_argument("--out", type=Path, default=Path("inn-qa"))
parser.add_argument("--url", default="http://127.0.0.1:8765/")
args = parser.parse_args()
out = args.out
out.mkdir(parents=True, exist_ok=True)
httpd = None
if args.root:
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    httpd = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(Handler, directory=str(args.root.resolve())))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    args.url = f"http://127.0.0.1:{httpd.server_port}/"
url = args.url + ("&" if "?" in args.url else "?") + "skipOpening=1"
report = {}
errors = []
dialog_sel = "#npc-talk-dialog"
line_sel = dialog_sel + " .npc-talk-line"
rest_sel = "#inn-rest-dialog"
storage_sel = "#inn-storage-dialog"


def shot(p, name):
    p.screenshot(path=str(out / name), timeout=25000)


def ev(p, js, arg=None):
    return p.evaluate(js, arg)


def wait_dialog(p, sel=dialog_sel, timeout=8000):
    p.locator(sel + "[open]").wait_for(timeout=timeout)


def closed(p, sel=dialog_sel):
    p.locator(sel + "[open]").wait_for(state="hidden", timeout=10000)


def clicked(p, sel):
    p.locator(sel).click(timeout=12000)


def full_line(p):
    # ARIA contains the complete source line, including the portion not yet
    # visually rendered. DOM text is a fallback for instant display mode.
    return ev(p, """() => {let l=document.querySelector('#npc-talk-dialog .npc-talk-line');return l.getAttribute('aria-label')||l.textContent}""")


def finish_typing(p):
    if p.locator(line_sel + " .dialogue-char-rest").count():
        # A click anywhere in the speech text should finish the current page,
        # not erroneously skip to the next one or close the dialog.
        line = full_line(p)
        clicked(p, line_sel)
        assert p.locator(dialog_sel + "[open]").count(), "speech click closed while typing"
        assert full_line(p) == line, "speech click skipped dialogue while typing"
    p.wait_for_function("()=>!document.querySelector('#npc-talk-dialog .dialogue-char-rest')", timeout=10000)


def play_sequence(p, max_steps=15, alternate=True):
    lines = []
    for k in range(max_steps):
        if not p.locator(dialog_sel + "[open]").count():
            break
        finish_typing(p)
        lines.append(full_line(p))
        if p.locator(".reply-tray [data-answer]").count():
            p.locator(".reply-tray [data-answer]").first.click()
        elif alternate and k % 2 == 0:
            p.keyboard.press("Space")
        else:
            clicked(p, line_sel)
        p.wait_for_timeout(120)
    assert not p.locator(dialog_sel + "[open]").count(), f"dialogue did not end after {max_steps} pages: {lines}"
    return lines


def snapshot(p):
    return ev(p, """()=>({
        screen:state.screen,gold:state.gold,quote:economyInnQuote(),
        economy:JSON.parse(JSON.stringify(economyLedger)),
        party:getParty().map(c=>({id:c.id,hp:c.hp,sp:c.sp,maxHp:effectiveStats(c).maxHp,maxSp:c.maxSp})),
        inventory:{...inventory},materials:{...materials},
        equip:JSON.parse(JSON.stringify(equipment))
    })""")


def go_town(p):
    if ev(p, "()=>state.screen") == "home":
        clicked(p, "#town-entry-button")
    else:
        clicked(p, f"#{ev(p, '()=>state.screen')} [data-screen=town]")
    p.wait_for_function("()=>state.screen==='town'")
    p.wait_for_timeout(350)


def visit(p, name):
    if ev(p, "()=>state.screen") != "town":
        go_town(p)
    clicked(p, f'#town [data-screen="{name}"]')
    p.wait_for_function("name=>state.screen===name", arg=name)


def is_visually_hidden(p, selector):
    return ev(p,"""sel=>{let e=document.querySelector(sel);if(!e)return true;for(let n=e;n;n=n.parentElement){let c=getComputedStyle(n);if(c.display==='none'||c.visibility==='hidden'||Number(c.opacity)<0.01)return true;}return e.getBoundingClientRect().width===0||e.getBoundingClientRect().height===0}""",selector)


def test_idle(p, actor, report_key, virtual=False):
    wait_dialog(p)
    finish_typing(p)
    line = full_line(p)
    assert p.locator(dialog_sel).get_attribute("data-actor") == actor
    p.clock.fast_forward(21500)
    assert full_line(p) == line and p.locator(dialog_sel+"[open]").count()==1
    play_sequence(p)
    caption = p.locator("#inn .facility-greeting-line p" if actor=="noel" else "#training .workshop-greeting-line p")
    assert caption.is_visible()
    line=caption.inner_text()
    p.mouse.move(13,13)
    e=p.evaluate_handle("document.activeElement")
    start=time.monotonic()
    if virtual: p.clock.fast_forward(17500)
    else: p.wait_for_timeout(17500)
    assert caption.inner_text()==line
    if virtual: p.clock.fast_forward(3500)
    p.wait_for_function("([el,old])=>el.textContent!==old",arg=[caption.element_handle(),line],timeout=9000)
    elapsed=time.monotonic()-start
    assert virtual or 19 <= elapsed < 28, elapsed
    p.wait_for_timeout(550)
    assert not p.locator("dialog[open]").count()
    assert p.evaluate("el=>el===document.activeElement",e)
    idle_line=caption.inner_text()
    assert idle_line and idle_line!=line
    shot(p, f"{report_key}.png")
    p.clock.fast_forward(21000)
    assert caption.inner_text()==idle_line and not p.locator("dialog[open]").count()
    report[report_key]={"elapsed_s":21 if virtual else round(elapsed,2),"virtual_clock":virtual,"original":line,"extra":idle_line,"focus_held":True}

with sync_playwright() as play:
    executable = os.environ.get("CHROMIUM_EXECUTABLE")
    browser = play.chromium.launch(
        headless=True,
        **({"executable_path": executable} if executable else {}),
        args=["--no-sandbox", "--disable-dev-shm-usage", "--enable-unsafe-swiftshader"])
    p = browser.new_page(viewport={"width":1366,"height":768}, device_scale_factor=1, locale="ja-JP")
    p.set_default_timeout(12000)
    p.clock.install()
    p.on("pageerror", lambda e: (errors.append(str(e)), print("page error",e,flush=True)))
    try:
        p.goto(url, wait_until="domcontentloaded", timeout=60000)
        p.wait_for_function("()=>typeof showScreen==='function'&&typeof fieldState!=='undefined'&&typeof KotamaDialogue!=='undefined'&&document.body.dataset.screen==='home'",timeout=30000)
        # Seed one isolated local test profile with post-opening progression;
        # the actual UI controls, transaction functions and save path are
        # exercised below unchanged.
        ev(p, """()=>{
          state.party=['kotama','warrior','knight','mage','healer'];
          state.gold=120;state.firstStageStarted=true;
          economyRestore(null);
          if(typeof TOWN_INTRO!=='undefined'){
            fieldState.flags[TOWN_INTRO.complete]=true;
          }
          fieldState.flags['story-6f-inn-greeting']=true;
          inventory.potion=3;materials.slime_jelly=2;
          for(const c of getParty()){c.hp=2;c.sp=1}
          dialogueSpeed='normal';
          if(document.querySelector('#bgm-toggle'))document.querySelector('#bgm-toggle').checked=false;
          if(document.querySelector('#se-toggle'))document.querySelector('#se-toggle').checked=false;
          showScreen('home');
          if(!persistAutoSave())throw new Error('fixture save failed');
        }""")
        assert snapshot(p)["quote"]["price"] == 0
        starting = snapshot(p)
        visit(p, "inn")
        wait_dialog(p)
        assert p.locator(dialog_sel).get_attribute("data-actor") == "noel"
        finish_typing(p)
        shot(p,"inn-first-visit.png")
        lines = play_sequence(p)
        all_lines = " ".join(lines)
        assert "宿" in all_lines and "無料" in all_lines and "預" in all_lines, lines
        wait_dialog(p, "#kotama-choice-dialog")
        assert "0G" in p.locator("#kotama-choice-message").text_content()
        assert not snapshot(p)["economy"]["firstStayed"], "free entitlement consumed before consent"
        shot(p,"inn-free-confirm.png")
        # Cancellation must preserve the first free stay.
        clicked(p, "#kotama-choice-dialog [data-choice-cancel]")
        closed(p, "#kotama-choice-dialog")
        assert not snapshot(p)["economy"]["firstStayed"]
        report["first_visit"] = {"lines":lines, "cancel_kept_free":True}
        # The manual stay button uses identical economy checks.
        clicked(p, "#economy-inn-button")
        wait_dialog(p, "#kotama-choice-dialog")
        assert "0G" in p.locator("#kotama-choice-message").text_content()
        clicked(p, "#kotama-choice-dialog [data-choice-accept]")
        wait_dialog(p,rest_sel,timeout=5000)
        p.wait_for_timeout(650)
        shot(p,"inn-rest-night.png")
        # Wait and record the result phase before the animation closes.
        p.wait_for_function("()=>{const d=document.querySelector('#inn-rest-dialog');return d?.open&&(/回復しました|回復完了|おはよう/.test(d.innerText))}",timeout=8000)
        p.wait_for_timeout(600)
        shot(p,"inn-rest-morning.png")
        closed(p,rest_sel)
        after=snapshot(p)
        assert after["gold"]==starting["gold"] and after["economy"]["firstStayed"], after
        assert after["quote"]["price"]>0
        assert all(x["hp"]>2 and x["sp"]>1 for x in after["party"]), after["party"]
        saved=ev(p,"()=>JSON.parse(localStorage.getItem('fantasyRpgSave'))")
        assert saved["economy"]["firstStayed"] is True
        report["free_stay"]={"gold":after["gold"],"party":after["party"],"next_quote":after["quote"]}
        # Optional post-rest NPC line should be finished before opening storage.
        if p.locator(dialog_sel+"[open]").count():
            play_sequence(p)

        # Store an item, material and return scroll using the actual controls.
        clicked(p,"#inn-storage-button")
        wait_dialog(p,storage_sel)
        def transfer(mode,label,count):
            clicked(p,f'{storage_sel} [data-storage-mode="{mode}"]')
            s=p.locator('#inn-storage-item')
            options=s.locator('option').all_text_contents()
            selected=next((x for x in options if x.startswith(label+" ×")),None)
            assert selected, (label,options)
            s.select_option(label=selected)
            p.locator('#inn-storage-count').fill(str(count))
            clicked(p,f'{storage_sel} [data-storage-apply]')
            p.wait_for_function("()=>/預けました|引き取りました/.test(document.querySelector('#inn-storage-dialog .storage-feedback').textContent)")
        base=snapshot(p)
        transfer("deposit","回復薬",2)
        transfer("deposit","スライムゼリー",1)
        transfer("deposit","帰還の書",1)
        stored=snapshot(p)
        assert stored["inventory"]["potion"]==base["inventory"]["potion"]-2
        assert stored["materials"]["slime_jelly"]==base["materials"]["slime_jelly"]-1
        assert stored["economy"]["innStorage"]["items"]["potion"]==2
        assert stored["economy"]["innStorage"]["materials"]["slime_jelly"]==1
        assert stored["economy"]["innStorage"]["items"]["return-scroll"]==1
        assert ev(p,"()=>returnScrollPurchaseRoom('return-scroll')")==2
        assert stored["equip"]==base["equip"] and stored["gold"]==base["gold"]
        clicked(p,'[data-storage-mode=withdraw]')
        shot(p,"inn-storage.png")
        transfer("withdraw","回復薬",1)
        transfer("withdraw","帰還の書",1)
        stored=snapshot(p)
        assert stored["inventory"]["potion"]==base["inventory"]["potion"]-1
        assert stored["economy"]["innStorage"]["items"]["potion"]==1
        assert stored["inventory"]["return-scroll"]==base["inventory"]["return-scroll"]
        assert stored["economy"]["innStorage"]["items"].get("return-scroll",0)==0
        assert ev(p,"()=>JSON.parse(localStorage.getItem('fantasyRpgSave')).economy.innStorage")==stored["economy"]["innStorage"]
        clicked(p,'[data-storage-close]')
        closed(p,storage_sel)
        report["storage"]={"remaining":stored["economy"]["innStorage"],"return_scroll_cap_retained":True,"equip_and_gold_unchanged":True}

        clicktalk = '#inn [data-npc-talk=noel]'
        if p.locator(dialog_sel+"[open]").count()==0:
            clicked(p,clicktalk)
        test_idle(p,"noel","idle-inn")
        shot(p,"inn-menu.png")
        visit(p,"training")
        wait_dialog(p)
        finish_typing(p)
        assert is_visually_hidden(p,"#progression-panel"), "workshop operation panel remains visible behind dialogue"
        shot(p,"workshop-conversation.png")
        intro_smith=play_sequence(p)
        assert "素材" in " ".join(intro_smith) and "強化" in " ".join(intro_smith)
        assert snapshot(p)["economy"]["workshopIntroduced"]
        report["workshop_first_visit"]=intro_smith
        clicked(p,"#workshop-service-menu [data-npc-talk=smith]")
        test_idle(p,"smith","idle-workshop",virtual=True)
        shot(p,"workshop.png")
        workbench = "#workshop-service-menu [data-workshop-view=gear]"
        assert p.locator("#progression-panel").is_hidden()
        assert p.locator(workbench).is_visible()
        clicked(p,workbench)
        assert p.locator("#progression-panel").is_visible()
        clicked(p,"#workshop-service-menu [data-npc-talk=smith]")
        wait_dialog(p)
        finish_typing(p)
        assert is_visually_hidden(p,"#progression-panel"), "opened workbench shows through manual dialogue"
        play_sequence(p)
        assert p.locator("#progression-panel").is_visible()
        p.keyboard.press("Escape")
        assert p.locator("#progression-panel").is_hidden()
        assert p.locator(workbench+":focus").count()==1
        clicked(p,workbench)
        # Main workshop content and essential menu must remain accessible
        # after the dialogue overlay closes, both desktop and landscape phone.
        assert p.locator("#progression-panel").is_visible()
        assert p.locator("#workshop-service-menu [data-workshop-view=gear]").is_visible()
        p.set_viewport_size({"width":844,"height":390})
        p.wait_for_timeout(400)
        shot(p,"workshop-mobile.png")
        clicked(p,"#workshop-service-menu [data-npc-talk=smith]")
        wait_dialog(p)
        finish_typing(p)
        assert is_visually_hidden(p,"#progression-panel"), "workshop panel visible behind mobile dialogue"
        shot(p,"workshop-mobile-dialogue.png")
        play_sequence(p)

        # Repeat first-night check after reload, not merely during same JS session.
        p.reload(wait_until="domcontentloaded",timeout=60000)
        p.wait_for_function("()=>document.body.dataset.screen==='home'&&typeof economyInnQuote==='function'")
        assert snapshot(p)["economy"]["firstStayed"]
        assert snapshot(p)["economy"]["workshopIntroduced"]
        assert snapshot(p)["economy"]["innStorage"]==stored["economy"]["innStorage"]
        visit(p,"inn")
        p.wait_for_timeout(780)
        assert not p.locator(dialog_sel+"[open]").count(), "return visit should be passive"
        clicked(p,clicktalk)
        wait_dialog(p)
        repeated=play_sequence(p)
        assert not p.locator("#kotama-choice-dialog[open]").count(), "free-stay tutorial returned after reload"
        # Persisted contents are still retrievable after reload.
        clicked(p,"#inn-storage-button")
        wait_dialog(p,storage_sel)
        transfer("withdraw","スライムゼリー",1)
        transfer("withdraw","回復薬",1)
        assert snapshot(p)["economy"]["innStorage"]=={"items":{},"materials":{}}
        clicked(p,"[data-storage-close]")
        closed(p,storage_sel)
        report["storage"]["reload_and_retrieval"]=True
        quote=snapshot(p)["quote"]["price"]
        gold=snapshot(p)["gold"]
        assert quote>0
        clicked(p,"#economy-inn-button")
        wait_dialog(p,"#kotama-choice-dialog")
        assert f"{quote}G" in p.locator("#kotama-choice-message").text_content()
        clicked(p,"#kotama-choice-dialog [data-choice-accept]")
        wait_dialog(p,rest_sel,timeout=5000)
        closed(p,rest_sel)
        assert snapshot(p)["gold"]==gold-quote
        report["paid_repeat"]={"quote":quote,"gold_after":gold-quote,"greeting":repeated}

        # Capture the other existing facility surfaces, verify the controls
        # still work (no new functionality is mocked), and demonstrate that
        # speech-area click + Space are shared outside inn/workshop as well.
        p.set_viewport_size({"width":1366,"height":768})
        if p.locator(dialog_sel+"[open]").count():
            play_sequence(p)
        go_town(p)
        p.wait_for_timeout(700)
        shot(p,"town.png")
        visit(p,"guild")
        p.wait_for_timeout(850)
        assert not p.locator("#npc-talk-dialog[open]").count()
        p.locator('#guild button[data-npc-talk="serina"]:visible').first.click()
        wait_dialog(p)
        finish_typing(p)
        shot(p,"guild-dialogue.png")
        play_sequence(p)
        shot(p,"guild.png")
        assert p.locator('#guild [data-screen=formation]').first.is_visible()
        visit(p,"association")
        p.wait_for_timeout(700)
        shot(p,"association.png")
        clicked(p,"#association .town-room-actions [data-npc-talk=elder]")
        wait_dialog(p)
        finish_typing(p)
        shot(p,"association-dialogue.png")
        play_sequence(p)
        visit(p,"shop")
        p.wait_for_timeout(700)
        if p.locator(dialog_sel+"[open]").count():
            play_sequence(p)
        shot(p,"shop.png")
        clicked(p,"#shop-service-menu [data-npc-talk=miruka]")
        wait_dialog(p)
        finish_typing(p)
        shot(p,"shop-dialogue.png")
        play_sequence(p)
        clicked(p,"#shop-service-menu [data-shop-service=buy]")
        p.wait_for_timeout(350)
        shot(p,"shop-buy.png")
        p.set_viewport_size({"width":844,"height":390})
        p.wait_for_timeout(400)
        shot(p,"shop-buy-mobile.png")
        assert p.locator("#shop-service-menu [data-shop-service=leave]").is_visible()
        report["other_facilities"]=["town","guild","association","shop","shop-buy"]
        report["workshop_dialogue_panel_hidden"] = True
        assert not errors, errors
        report["passed"]=True
    except Exception as e:
        report.update(passed=False,error=str(e),traceback=traceback.format_exc())
        try:
            report["diagnostic"]=ev(p,"()=>({screen:document.body.dataset.screen,dialogs:[...document.querySelectorAll('dialog[open]')].map(x=>x.id),text:document.querySelector('.npc-talk-line')?.textContent})")
            shot(p,"failure.png")
        except Exception:
            pass
        print(report["traceback"],flush=True)
    finally:
        report["page_errors"]=errors
        (out/"results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
        print(json.dumps(report,ensure_ascii=False),flush=True)
        browser.close()
        if httpd:
            httpd.shutdown()
    assert report["passed"],report.get("error")
