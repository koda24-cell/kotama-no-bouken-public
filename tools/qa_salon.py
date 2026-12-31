"""PC visual regression, in an isolated, disposable browser session."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path("atelier-qa")
out.mkdir(exist_ok=True)
errors, metrics = [], {}

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, args=[
        "--no-sandbox", "--disable-dev-shm-usage", "--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="ja-JP")
    page.set_default_timeout(8000)
    page.on("pageerror", lambda e: errors.append(str(e)))

    def shot(name, selector):
        page.locator(selector).first.wait_for(state="visible")
        page.wait_for_timeout(560)
        page.screenshot(path=str(out / f"salon-{name}.png"), timeout=25000)
        metrics[name] = page.evaluate("""s => {
          const el = document.querySelector(s);
          const {x,y,width,height} = el.getBoundingClientRect();
          const controls = [...document.querySelectorAll('dialog[open] button, .screen.active button')].filter(n=>n.offsetHeight);
          return {box:[x,y,width,height].map(Math.round), wide:controls.filter(n=>n.scrollWidth>n.clientWidth+4).map(n=>n.id||n.textContent.slice(0,14))};
        }""", selector)
        print(name, metrics[name], flush=True)

    def dismiss():
        page.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
        page.wait_for_timeout(130)

    def show(name, selector):
        page.evaluate("s=>showScreen(s)", name)
        page.wait_for_timeout(880)
        dismiss()
        shot(name, selector)

    def click(selector):
        page.locator(selector).first.click()
        page.mouse.move(670, 605)

    try:
        page.goto("http://127.0.0.1:8765/?skipOpening=1", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("()=>typeof showScreen==='function' && document.body.dataset.screen==='home'", timeout=30000)
        page.evaluate("""()=>{
          state.party=['kotama','warrior','knight','mage','healer'];
          state.gold=120; state.firstStageStarted=true;
          economyRestore(null);
          fieldState.flags[TOWN_INTRO.complete]=true;
          fieldState.flags['story-6f-inn-greeting']=true;
          inventory.potion=3; materials.slime_jelly=2;
          economyLedger.workshopIntroduced=true;
          economyLedger.firstStayed=true;
          $('bgm-toggle').checked=$('se-toggle').checked=false;
          showScreen('home');
        }""")
        show("town", "#town-service-menu")
        page.locator("#town-service-menu button[data-screen=inn]").hover()
        shot("town-hover", "#town-service-menu")
        page.mouse.move(670, 605)
        show("training", "#progression-panel")
        click("#progression-panel [data-training-character=mage]")
        shot("training-mage", "#progression-panel [data-training-character=mage][aria-pressed=true]")
        click("#progression-panel [data-training-character=kotama]")
        click("#progression-panel button[data-forge-mode=make]")
        shot("training-craft", "#progression-panel .progression-grid>section:first-child")
        assert not page.locator("#progression-panel .progression-grid>section:last-child").is_visible()
        click("#progression-panel button[data-forge-mode=enhance]")
        assert page.locator("#progression-panel .progression-grid>section:last-child").is_visible()
        show("guild", "#guild-service-menu")
        click("#guild [data-guild-document=registration]")
        shot("guild-document", "#guild-registration-document[open]")
        dismiss()
        show("association", "#association .town-room-actions")
        click("#association-board-object")
        shot("board", "#economy-guild-dialog[open]")
        dismiss()
        click("#association [data-guild-document=rank]")
        shot("rank", "#guild-rank-document[open]")
        dismiss()
        show("inn", "#inn-service-menu")
        click("#inn-storage-button")
        shot("storage", "#inn-storage-dialog[open]")
        dismiss()
        show("shop", "#shop-service-menu")
        click("#shop-service-menu [data-shop-service=buy]")
        shot("shop-buy", "#shop-items .shop-shelf")
        if page.locator("#shop-category-tabs [data-category=ledger]").is_visible():
            click("#shop-category-tabs [data-category=ledger]")
            shot("shop-ledger", "#shop-items")
        click("#shop-service-menu [data-shop-service=sell]")
        shot("shop-sell", "#shop-items")
        page.set_viewport_size({"width": 1918, "height": 936})
        page.evaluate("""()=>{
          state.gold=600;
          for (const id of Object.keys(materialNames)) {
            materials[id]=12; materialObtainedTotals[id]=24; materialSoldTotals[id]=10;
          }
          showScreen('training');
        }""")
        page.wait_for_timeout(880)
        dismiss()
        shot("forge", "#progression-panel")
        click("#progression-panel button[data-forge-mode=make]")
        shot("forge-recipes", "#progression-panel .progression-grid>section:first-child")
        click("#progression-panel [data-training-character=mage]")
        assert page.locator("#progression-panel button[data-forge-mode=make]").get_attribute("aria-pressed") == "true"
        page.set_viewport_size({"width": 1280, "height": 720})
        click("#progression-panel button[data-forge-mode=enhance]")
        shot("forge-compact", "#progression-panel")
        assert not errors, errors
    except Exception:
        page.screenshot(path=str(out / "salon-failure.png"))
        raise
    finally:
        (out / "salon-results.json").write_text(json.dumps({"screens": metrics, "errors": errors}, ensure_ascii=False, indent=2))
        browser.close()
