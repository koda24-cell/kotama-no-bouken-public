"""Local, disposable desktop profile. No external state or save data is used."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path("atelier-qa")
out.mkdir(exist_ok=True)
screens = {}
errors = []
with sync_playwright() as play:
    executable = os.environ.get("CHROMIUM_EXECUTABLE")
    browser = play.chromium.launch(headless=True, **({"executable_path": executable} if executable else {}), args=["--no-sandbox", "--disable-dev-shm-usage", "--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ja-JP")
    page.set_default_timeout(10000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    def shot(name, selector):
        page.locator(selector).first.wait_for(state="visible")
        page.wait_for_timeout(540)
        page.screenshot(path=str(out / f"ledger-{name}.png"), timeout=20000)
        screens[name] = page.evaluate("""s => {
          const root = document.querySelector(s);
          const rect = root.getBoundingClientRect();
          const boxes = [...root.querySelectorAll('button,select,input')].filter(el=>el.offsetWidth>0);
          return {width:Math.round(rect.width),height:Math.round(rect.height),
            controls:boxes.length, textsTooWide:boxes.filter(e=>e.scrollWidth>e.clientWidth+4).map(b=>b.textContent.slice(0,28)).slice(0,20)};
        }""", selector)
        print(name, screens[name], flush=True)
    def show(name):
        page.evaluate("s=>showScreen(s)", name)
    def click(selector):
        page.locator(selector).first.click()
    try:
        page.goto("http://127.0.0.1:8765/?skipOpening=1", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("()=>typeof showScreen==='function' && document.body.dataset.screen==='home'",timeout=30000)
        page.evaluate("""()=>{
          fieldState.flags[TOWN_INTRO.complete]=true;
          state.firstStageStarted=true;
          state.party=['kotama','warrior','knight','mage','healer'];
          inventory.potion=3;materials.slime_jelly=2;
          $('bgm-toggle').checked=$('se-toggle').checked=false;
          showScreen('home');
          if(!persistAutoSave()) throw new Error('disposable fixture save failed');
          setupOpening()();
        }""")
        shot("start", "#opening-save-list button")
        click("#opening-transfer")
        shot("transfer", "#save-transfer-dialog[open]")
        click("[data-transfer-close]")
        show("home")
        click("#list-button")
        shot("menu", "#list-menu")
        click("#save-button")
        shot("save", "#save-dialog")
        click("#save-slot-list [data-slot='1']")
        shot("confirm", "#save-confirm-dialog[open]")
        click("[data-save-cancel]")
        click("#save-dialog-close")
        assert page.evaluate("!localStorage.getItem('kotamaSaveSlot1')")
        page.evaluate("openLoadDialog()")
        shot("load", "#load-dialog")
        click("#load-dialog-close")
        click("#list-button")
        click("#event-gallery-button")
        shot("events", "#event-gallery")
        page.evaluate("$('event-gallery-button').click()")
        click("#home-service-menu [onclick*='openFieldInventory']")
        shot("status", "#field-status-detail")
        click("[data-status-id=knight]")
        assert page.locator("[data-status-id=knight]").first.get_attribute("aria-pressed")=="true"
        shot("status-knight", "#field-status-detail")
        for kind in ("items","skills","formation","mission","settings","training"):
            click("#field-inventory-"+kind+"-tab")
            assert page.locator("#field-inventory-"+kind+"-tab").get_attribute("aria-current")=="true"
            shot("inv-"+kind, "#field-inventory-list")
        click("#field-return-to-exploration")
        page.wait_for_function("()=>!!document.querySelector('#training #progression-panel')")
        show("settings")
        shot("sound", "#settings-sound")
        for key in ("display","game","data"):
            click("[data-settings-section="+key+"]")
            shot("settings-"+key, "#settings-"+key)
        click("#settings-credits-open")
        shot("credits", "#settings-credits-dialog[open]")
        page.evaluate("$('settings-credits-dialog').close()")
        show("compendium")
        shot("compendium", "#compendium-list")
        show("achievements")
        shot("achievements", "#achievement-list")
        show("formation")
        shot("formation", "#formation-gallery-rail")
        page.evaluate("showScreen('training','tree')")
        shot("tree", "#progression-panel")
        click("#skills-service-menu [data-skills-view=learned]")
        shot("learned", "#progression-panel")
        page.evaluate("state.party=['kotama'];showScreen('formation')")
        click("#formation-gallery-rail button[data-row]:has(.fg-slot-plus):enabled")
        shot("recruitment", ".fg-recruit-dialog[open]")
        assert not errors, errors
    except Exception:
        page.screenshot(path=str(out/"ledger-failure.png"), timeout=15000)
        raise
    finally:
        (out / "ledger-results.json").write_text(json.dumps({"screens":screens,"errors":errors},ensure_ascii=False,indent=2))
        browser.close()
