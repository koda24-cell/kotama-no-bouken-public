"""Local, disposable desktop profile. No external state or save data is used."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path("atelier-qa")
out.mkdir(exist_ok=True)
screens = {}
errors = []
motion = []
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
            controls:boxes.length, textsTooWide:boxes.filter(e=>!e.matches('.training-ref-node')&&e.scrollWidth>e.clientWidth+4).map(b=>b.textContent.slice(0,28)).slice(0,20)};
        }""", selector)
        print(name, screens[name], flush=True)
    def show(name):
        page.evaluate("s=>showScreen(s)", name)
    def click(selector):
        page.locator(selector).first.click()
    try:
        page.goto("http://127.0.0.1:8765/?skipOpening=1", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("()=>typeof showScreen==='function' && document.body.dataset.screen==='home'",timeout=30000)
        candidate = bool(page.locator("#lumiere-city").count())
        if candidate:
            page.on("console", lambda msg: motion.append(msg.text) if msg.text.startswith("folio-") else None)
            page.evaluate("""() => document.addEventListener('animationstart', e => {
              if (e.animationName.startsWith('folio-'))
                console.debug(e.animationName, document.body.dataset.screen, e.target.className || e.target.id);
            })""")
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
        if candidate:
            page.locator("#list-button").focus()
            page.keyboard.press("ArrowDown")
            assert page.locator("#list-menu button:focus").count()==1
            assert page.locator("#save-dialog").is_hidden()
            page.keyboard.press("Escape")
            assert page.locator("#list-menu").is_hidden()
            click("#list-button")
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
        if candidate:
            click("#event-gallery .folio-records-heading button")
            assert page.locator("#event-gallery").is_hidden()
        else:
            page.evaluate("$('event-gallery-button').click()")
        click("#home-service-menu [onclick*='openFieldInventory']")
        shot("status", "#field-status-detail")
        click("[data-status-id=knight]")
        assert page.locator("[data-status-id=knight]").first.get_attribute("aria-pressed")=="true"
        shot("status-knight", "#field-status-detail")
        if candidate:
            def portrait_motion():
                return page.locator("#field-status-detail .field-status-art img").first.evaluate(
                    "el=>getComputedStyle(el).animationName.includes('folio-portrait')")
            assert portrait_motion()
            page.emulate_media(reduced_motion="reduce")
            assert portrait_motion()  # PC default
            page.locator('[data-city-mode="auto"]').evaluate("button=>button.click()")
            assert not portrait_motion()
            page.emulate_media(reduced_motion="no-preference")
            page.evaluate("document.body.dataset.uiEffects='reduced'")
            assert not portrait_motion()
            page.evaluate("document.body.dataset.uiEffects=uiEffects")
            assert portrait_motion()
            page.locator("#field-inventory-status-tab").focus()
            page.keyboard.press("ArrowRight")
            assert page.locator("#field-inventory-skills-tab").get_attribute("aria-current")=="true"
        for kind in ("items","skills","formation","mission","settings","training"):
            click("#field-inventory-"+kind+"-tab")
            assert page.locator("#field-inventory-"+kind+"-tab").get_attribute("aria-current")=="true"
            shot("inv-"+kind, "#field-inventory-list")
            if candidate and kind == "items":
                click("#field-inventory-list [data-item-detail]")
                assert page.locator("#field-inventory-list .field-item-inline-detail").is_visible()
                assert page.locator("#field-inventory-list [data-discard]:visible").count()==0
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
        if candidate:
            page.evaluate("""()=>{
              for(const id of Object.keys(MONSTER_ECOLOGY_PUBLIC).filter(id=>id.startsWith("field:")).slice(0,6))
                monsterRecords[id]={encountered:true,defeated:true,encounters:1,defeats:1};
              renderMonsterCompendium();
            }""")
            shot("compendium-index", "#compendium-list .compendium-card")
            cards = page.locator("#compendium-list .compendium-card")
            cards.first.focus()
            page.keyboard.press("ArrowRight")
            assert cards.nth(1).get_attribute("aria-pressed")=="true"
        show("achievements")
        shot("achievements", "#achievement-list")
        show("formation")
        shot("formation", "#formation-gallery-rail")
        if candidate:
            page.evaluate("stageCleared[1]=stageCleared[2]=true;renderFormation()")
            shot("formation-expanded", ".folio-next")
            click(".fg-move")
            shot("formation-move", ".fg-move[aria-pressed=true]")
            tags=page.locator("#formation-gallery-rail .fg-slot small").all_inner_texts()
            assert tags.count("移動元")==1 and tags.count("ここへ移動")==1 and tags.count("入れ替え")==4,tags
            click(".fg-move")
            page.locator(".folio-next").focus()
            page.keyboard.press("Enter")
            page.wait_for_function("()=>document.querySelector('.folio-next').getAttribute('aria-disabled')==='true'")
            shot("formation-last",".folio-prev")
            assert page.evaluate("()=>{const r=document.getElementById('character-roster');return r.scrollWidth-r.scrollLeft-r.clientWidth<2}")
            click(".folio-prev")
            page.wait_for_function("()=>document.getElementById('character-roster').scrollLeft<2")
            page.evaluate("stageCleared[1]=stageCleared[2]=false;renderFormation()")
        page.evaluate("showScreen('training','tree')")
        shot("tree", "#progression-panel")
        click("#skills-service-menu [data-skills-view=learned]")
        shot("learned", "#progression-panel")
        page.evaluate("state.party=['kotama'];showScreen('formation')")
        click("#formation-gallery-rail button[data-row]:has(.fg-slot-plus):enabled")
        shot("recruitment", ".fg-recruit-dialog[open]")
        if candidate and page.locator(".fg-job-card:has-text('未登録')").count():
            click(".fg-job-card:has-text('未登録')")
            shot("recruit-look", ".fg-look-step[open]")
            click(".fg-look-step .fg-recruit-nav .primary-button")
            shot("recruit-color", ".fg-color-step[open]")
            click(".fg-color-step .fg-recruit-nav .primary-button")
            shot("recruit-personality", ".fg-personality-step[open]")
        assert not errors, errors
    except Exception:
        page.screenshot(path=str(out/"ledger-failure.png"), timeout=15000)
        raise
    finally:
        (out / "ledger-results.json").write_text(json.dumps({"screens":screens,"errors":errors,"motion":sorted(set(motion))},ensure_ascii=False,indent=2))
        browser.close()
