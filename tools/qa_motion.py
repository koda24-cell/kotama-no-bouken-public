"""Desktop-only checks for city transitions. No imported save or dungeon launch."""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path("atelier-qa")
out.mkdir(exist_ok=True)
report = {"errors": [], "actions": {}}

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE"),
                                 args=["--no-sandbox", "--disable-dev-shm-usage", "--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="ja-JP", reduced_motion="reduce")
    page.set_default_timeout(3500)
    page.on("pageerror", lambda exc: report["errors"].append(str(exc)))

    def mark(label):
        page.evaluate("label=>window.sampleMotion(label)", label)

    def read(label, required=True):
        if required:
            page.wait_for_function("label=>window.motionLog[label].some(id=>id.startsWith('lumiere-'))",
                                   arg=label, polling="raf", timeout=1500)
        else:
            page.wait_for_timeout(105)
        ids = page.evaluate("label=>window.motionLog[label]", label)
        report["actions"][label] = ids
        if not required:
            assert not any(a.startswith("lumiere-") for a in ids), (label, ids)

    try:
        page.goto("http://127.0.0.1:8765/?skipOpening=1", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_function("()=>typeof showScreen==='function' && document.body.dataset.screen==='home'", timeout=8000)
        page.evaluate("""async()=>{
          fieldState.flags[TOWN_INTRO.complete]=true;
          state.firstStageStarted=true;
          state.party=['kotama','warrior','knight','mage','healer'];
          $('bgm-toggle').checked=$('se-toggle').checked=false;
          showScreen('home');
          await document.fonts.ready;
          // Collect new effects from the first frame. Remote screenshot time must
          // not determine whether a short-lived animation was observed.
          const seen=new WeakSet(document.getAnimations());
          const log=window.motionLog={};
          let key='';
          window.sampleMotion=k=>{key=k;log[k]=[]};
          function sample(){
            for(const animation of document.getAnimations()){
              if(seen.has(animation))continue;
              seen.add(animation);
              const name=animation.id||animation.animationName||'';
              if(key && /^(lumiere|folio|salon|arc|observatory)-/.test(name) && !log[key].includes(name))
                log[key].push(name);
            }
            requestAnimationFrame(sample);
          }
          sample();
          $('town-entry-button').addEventListener('click',()=>{window.departureTime=performance.now()},{once:true,capture:true});
        }""")
        page.wait_for_timeout(360)
        # On a fresh PC profile, both effects play before opening settings,
        # even when the OS requests reduced motion. Defaults are not saved.
        assert page.evaluate("""()=>document.body.hasAttribute('data-city-motion') &&
          localStorage.getItem('kotamaCityMotion')===null && localStorage.getItem('kotamaTravelCrest')===null &&
          document.querySelectorAll('[data-city-mode=always][aria-pressed=true],[data-travel-mode=always][aria-pressed=true]').length===2""")
        mark("home-town")
        page.locator("#town-entry-button").click()
        # The old status curtain is clipped. Check the actual painted crest.
        page.wait_for_function("""()=>{
          const n=document.querySelector('.lm-passage[data-room=town]');
          if(!n || !n.getClientRects().length)return false;
          const title=n.querySelector('strong');
          return +getComputedStyle(n).opacity>.95 && +getComputedStyle(title).opacity>.95 &&
            title.textContent===TOWN_LOCATION_NAMES.town && n.querySelector('.lm-rose');
        }""", polling="raf", timeout=2000)
        report["travel_capture_start_ms"] = page.evaluate("Math.round(performance.now()-departureTime)")
        page.screenshot(path=str(out / "motion-town.png"))
        page.wait_for_function("()=>state.screen==='town' && $('town-location-curtain').hidden")
        read("home-town")
        assert page.locator("#town-service-menu").is_visible()
        page.locator("#town-service-menu [data-screen=guild]").hover()
        assert page.locator("#town-service-menu .arc-dial").is_visible()
        report["fresh_pc_defaults"]=True
        page.emulate_media(reduced_motion="no-preference")

        # A second navigation and status hot switch must work during entry,
        # without redesigning any controls as part of this test.
        mark("town-home")
        page.locator('#town-service-menu [data-screen="home"]').click()
        page.wait_for_function("()=>state.screen==='home' && $('town-location-curtain').hidden")
        read("town-home")
        mark("status")
        page.locator("#home-service-menu [onclick*='openFieldInventory']").click()
        page.locator("#field-inventory-dialog[open]").wait_for()
        read("status")
        page.locator("#field-inventory-status-tab").focus()
        page.keyboard.press("ArrowRight")
        assert page.locator("#field-inventory-skills-tab").get_attribute("aria-current")=="true"
        page.keyboard.press("ArrowLeft")
        assert page.locator("#field-inventory-status-tab").get_attribute("aria-current")=="true"
        page.locator("#field-return-to-exploration").click()
        page.locator("#field-inventory-dialog[open]").wait_for(state="hidden")
        page.locator("#list-button").focus()
        page.keyboard.press("Enter")
        page.keyboard.press("ArrowDown")
        assert page.locator("#list-menu button:focus").count()==1
        assert page.locator("#save-dialog").is_hidden()
        page.locator("#list-button").click()
        assert page.locator("#list-menu").is_hidden()
        report["keyboard"]=True

        # Simulate a machine that finishes CSS animations before the router
        # commits. There must still be a visible title on the destination.
        fast_css=page.add_style_tag(content=".lm-passage,.lm-passage *{animation-duration:.01ms!important}")
        page.locator("#town-entry-button").click()
        page.wait_for_function("()=>state.screen==='town' && !townTravelPending")
        assert page.evaluate("""()=>{
          const n=document.querySelector('.lm-passage[data-room=town]');
          return !!n && getComputedStyle(n).opacity==="1" && getComputedStyle(n.querySelector('strong')).opacity==="1";
        }""")
        page.locator(".lm-passage").wait_for(state="detached")
        fast_css.evaluate("el=>el.remove()")
        page.evaluate("showScreen('home')")
        report["short_css"]=True

        for scene in ["formation","achievements","compendium","settings","shop","association","training","home"]:
            mark(scene)
            page.evaluate("name=>showScreen(name)",scene)
            page.wait_for_function("name=>document.body.dataset.screen===name",arg=scene)
            read(scene)
            if scene in ("formation","achievements","compendium","settings"):
                assert page.locator(".lm-leaf").count()==1

        page.evaluate("showScreen('settings')")
        page.locator('[data-settings-section="display"]').click()
        page.locator('[data-travel-mode="auto"]').click()
        page.locator('[data-city-mode="auto"]').click()
        page.evaluate("showScreen('home')")
        page.emulate_media(reduced_motion="reduce")
        page.locator(".lm-leaf").wait_for(state="detached")
        page.wait_for_timeout(350)
        mark("reduced-motion")
        page.locator("#town-entry-button").click()
        page.wait_for_function("()=>state.screen==='town' && $('town-location-curtain').hidden")
        assert page.locator(".lm-passage,.lm-leaf").count()==0
        page.evaluate("showScreen('home')")
        page.locator("#home-service-menu [onclick*='openFieldInventory']").click()
        page.locator("#field-inventory-dialog[open]").wait_for()
        read("reduced-motion", required=False)
        page.locator("#field-return-to-exploration").click()
        page.evaluate("showScreen('settings')")
        page.locator('[data-settings-section="display"]').click()
        page.locator("#travel-sample").click()
        page.locator(".lm-passage[data-sample]").wait_for()
        assert page.evaluate("getComputedStyle(document.querySelector('.lm-passage')).animationDuration==='0.27s'")
        page.locator(".lm-passage").wait_for(state="detached")
        assert page.locator('[data-travel-mode="auto"]').get_attribute("aria-pressed")=="true"
        page.locator('[data-travel-mode="always"]').click()
        page.evaluate("showScreen('home')")
        page.locator("#town-entry-button").click()
        page.wait_for_function("()=>state.screen==='town' && !townTravelPending")
        assert page.locator(".lm-passage[data-play=always]").is_visible()
        page.evaluate("showScreen('settings')")
        page.locator('[data-travel-mode="auto"]').click()
        page.evaluate("showScreen('home')")
        # The city opt-in is independent of the travel crest and never
        # enables animations under the in-game reduced effects setting.
        assert not page.locator("body[data-city-motion]").count()
        page.evaluate("showScreen('settings')")
        page.locator('[data-city-mode="always"]').click()
        assert page.locator('[data-travel-mode="auto"]').get_attribute("aria-pressed")=="true"
        assert page.evaluate("localStorage.getItem('kotamaCityMotion')==='always'")
        page.locator('button[data-ui-effects="reduced"]').click()
        assert not page.locator("body[data-city-motion]").count()
        page.locator('button[data-ui-effects="normal"]').click()
        page.evaluate("showScreen('guild')")
        mark("city-override")
        page.locator("#guild-service-menu [data-screen=formation]").first.focus()
        page.keyboard.press("ArrowDown")
        assert page.locator("#guild-service-menu :focus .arc-dial").is_visible()
        page.locator("#guild-service-menu [data-npc-talk]").click()
        assert page.locator(".npc-talk-face").evaluate("e=>parseFloat(getComputedStyle(e).animationDuration)>.3")
        page.wait_for_function("()=>motionLog['city-override'].includes('arc-halo')")
        page.keyboard.press("Escape")
        page.locator("#npc-talk-dialog").wait_for(state="hidden")
        page.evaluate("showScreen('formation')")
        page.locator("#formation-skills").click()
        page.wait_for_function("()=>motionLog['city-override'].includes('observatory-room')")
        assert page.locator(".meridian-scale").first.evaluate("e=>getComputedStyle(e).animationDuration==='140s'")
        read("city-override")
        page.evaluate("showScreen('settings')")
        page.locator('[data-city-mode="auto"]').click()
        assert not page.locator("body[data-city-motion]").count()
        page.evaluate("showScreen('home')")
        report["reduced_preview_and_override"]=True
        page.emulate_media(reduced_motion="no-preference")
        page.wait_for_timeout(370)

        # Leave just before the automatic first-visit greeting. An outgoing
        # screen must not act on a second click or keyboard command.
        mark("fast-exit")
        report["fast_exit"] = []
        for scene in ["inn", "training", "guild", "shop", "town"]:
            destination="home" if scene=="town" else "town"
            result=page.evaluate("""async ([name,dest])=>{
              economyLedger.firstStayed=economyLedger.workshopIntroduced=false;
              showScreen(name);
              await new Promise(resolve=>setTimeout(resolve,250));
              const visible=s=>[...$(name).querySelectorAll(s)].find(el=>el.getClientRects().length);
              const exit=visible('button[data-screen="'+dest+'"]');
              const talk=visible('button[data-npc-talk]');
              if(!exit||!talk)throw new Error("Missing actions for "+name);
              exit.focus();
              exit.click();
              if(!townTravelPending)throw new Error("Travel did not start");
              const blocked=!exit.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp',bubbles:true,cancelable:true}));
              talk.click();
              await new Promise(resolve=>setTimeout(resolve,500));
              return {scene:state.screen,blocked,ready:!townTravelPending,dialog:$('npc-talk-dialog').open};
            }""",[scene,destination])
            assert result==dict(scene=destination,blocked=True,ready=True,dialog=False),(scene,result)
            report["fast_exit"].append(scene)
        page.locator("#town-entry-button").click()
        page.wait_for_function("()=>state.screen==='town' && !townTravelPending")
        page.evaluate("showScreen('home')")

        report["save_focus"]=[]
        for action in ["save","load"]:
            page.evaluate("""action=>{
              showScreen("inn");
              $("list-button").click();
              $(action+"-button").click();
            }""",action)
            panel="#"+action+"-dialog"
            page.locator(panel).wait_for()
            page.wait_for_timeout(540)
            assert not page.locator("#npc-talk-dialog[open]").count()
            for key in ["Tab"]*5+["Shift+Tab"]*5:
                page.keyboard.press(key)
                assert page.locator(panel).evaluate("e=>e.contains(document.activeElement)")
            page.keyboard.press("Escape")
            page.locator(panel).wait_for(state="hidden")
            page.locator("#npc-talk-dialog[open][data-actor=noel]").wait_for()
            page.keyboard.press("Escape")
            page.locator("#npc-talk-dialog").wait_for(state="hidden")
            page.evaluate("showScreen('home')")
            report["save_focus"].append(action)
        for target in ["event-gallery-button","settings-menu-button","event-gallery-button"]:
            page.locator("#list-button").click()
            page.locator("#"+target).click()
            if target=="event-gallery-button":
                page.locator("#event-gallery").wait_for()
            else:
                assert page.locator("#event-gallery").evaluate("el=>el.hidden")
        report["journal_reopened"]=True
        page.locator("#list-button").click()
        page.locator("#event-gallery-button").click()
        page.locator("#event-gallery").wait_for(state="hidden")
        read("fast-exit")
        page.wait_for_timeout(400)
        # Check selector isolation in synthetic field/battle shells. No 3D
        # renderer, battle logic or real game navigation is started here.
        for shell in ["field","battle"]:
            mark("shell-"+shell)
            page.evaluate("""name=>{
              document.body.classList.remove("town-shell");
              document.body.dataset.screen=name;
              document.querySelectorAll('.screen').forEach(n=>n.classList.toggle('active',n.id===name));
              $('field-inventory-dialog').showModal();
            }""",shell)
            read("shell-"+shell, required=False)
            page.evaluate("$('field-inventory-dialog').close()")
        # An explicit Auto must survive reload. A touch-only tablet keeps
        # Auto even if its landscape viewport fits the full desktop layout.
        page.emulate_media(reduced_motion="reduce")
        page.reload(wait_until="domcontentloaded", timeout=15000)
        assert page.evaluate("""()=>!document.body.hasAttribute('data-city-motion') &&
          ['kotamaCityMotion','kotamaTravelCrest'].every(k=>localStorage.getItem(k)==='auto') &&
          document.querySelectorAll('[data-city-mode=auto][aria-pressed=true],[data-travel-mode=auto][aria-pressed=true]').length===2""")
        tablet = browser.new_page(viewport={"width":1180,"height":820}, has_touch=True, reduced_motion="reduce")
        tablet.goto(page.url, wait_until="domcontentloaded", timeout=15000)
        assert tablet.evaluate("""()=>typeof reducedCityMotion==='function' && reducedCityMotion() &&
          document.querySelectorAll('[data-city-mode=auto][aria-pressed=true],[data-travel-mode=auto][aria-pressed=true]').length===2""")
        tablet.close()
        report["saved_auto_and_touch_defaults"]=True
        assert not report["errors"], report["errors"]
        report["pass"]=True
    except Exception:
        report["pass"]=False
        page.screenshot(path=str(out / "motion-failure.png"))
        if page.evaluate("!!window.motionLog"):
            report["sampled"]=page.evaluate("window.motionLog")
        raise
    finally:
        print(json.dumps(report, ensure_ascii=False), flush=True)
        (out / "motion-results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        browser.close()
