"""Desktop-only checks for city transitions. No imported save or dungeon launch."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path("atelier-qa")
out.mkdir(exist_ok=True)
report = {"errors": [], "actions": {}}

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="ja-JP", reduced_motion="no-preference")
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
              if(key && /^(lumiere|folio|salon)-/.test(name) && !log[key].includes(name))
                log[key].push(name);
            }
            requestAnimationFrame(sample);
          }
          sample();
          $('town-entry-button').addEventListener('click',()=>{window.departureTime=performance.now()},{once:true,capture:true});
        }""")
        page.wait_for_timeout(360)
        mark("home-town")
        page.locator("#town-entry-button").click()
        page.wait_for_function("()=>motionLog['home-town'].includes('lumiere-travel')", polling="raf", timeout=1500)
        # Begin the capture a frame early. Chromium composites the next paint.
        page.wait_for_function("()=>performance.now()-departureTime>=175", polling="raf")
        report["travel_capture_start_ms"] = page.evaluate("Math.round(performance.now()-departureTime)")
        page.screenshot(path=str(out / "motion-town.png"))
        page.wait_for_function("()=>state.screen==='town' && $('town-location-curtain').hidden")
        read("home-town")
        assert page.locator("#town-service-menu").is_visible()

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

        for scene in ["formation","achievements","compendium","settings","shop","association","training","home"]:
            mark(scene)
            page.evaluate("name=>showScreen(name)",scene)
            page.wait_for_function("name=>document.body.dataset.screen===name",arg=scene)
            read(scene)

        page.emulate_media(reduced_motion="reduce")
        page.wait_for_timeout(350)
        mark("reduced-motion")
        page.locator("#town-entry-button").click()
        page.wait_for_function("()=>state.screen==='town' && $('town-location-curtain').hidden")
        page.evaluate("showScreen('home')")
        page.locator("#home-service-menu [onclick*='openFieldInventory']").click()
        page.locator("#field-inventory-dialog[open]").wait_for()
        read("reduced-motion", required=False)
        page.locator("#field-return-to-exploration").click()
        page.emulate_media(reduced_motion="no-preference")
        page.wait_for_timeout(370)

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
