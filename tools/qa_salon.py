"""PC visual regression, in an isolated, disposable browser session."""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path("atelier-qa")
out.mkdir(exist_ok=True)
errors, metrics = [], {}

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, executable_path=os.getenv("CHROMIUM_EXECUTABLE"), args=[
        "--no-sandbox", "--disable-dev-shm-usage", "--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="ja-JP")
    # Exercise the opt-in OS preference as well as ordinary tab animation.
    page.add_init_script("localStorage.setItem('kotamaCityMotion','auto')")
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

    def switch_motion(root):
        # The selection updates synchronously. Sample its first paint while
        # the controls are already clickable, not at the end of an animation.
        return page.evaluate("""s=>new Promise(done=>requestAnimationFrame(()=>{
          const work=document.querySelector(s);
          done(work.getAnimations({subtree:true}).filter(a=>a.id==="salon-switch")
            .map(a=>({target:a.effect.target.className, ms:a.effect.getTiming().duration})));
        }))""", root)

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
        page.evaluate("economyLedger.firstStayed=false")
        page.locator("#town-service-menu button[data-screen=inn]").hover()
        assert "無料" in page.locator(".town-street-line p").inner_text()
        page.mouse.move(670, 605)
        page.evaluate("economyLedger.firstStayed=true")
        page.locator("#town-service-menu button[data-screen=inn]").hover()
        shot("town-hover", "#town-service-menu")
        assert page.evaluate("""()=>{
            const price=economyInnQuote().price;
            return document.querySelector('#town .town-street-line p').textContent.includes(price ? price+' G' : '無料');
        }""")
        page.mouse.move(670, 605)
        page.locator("#town-service-menu [data-screen=guild]").focus()
        assert page.evaluate("""()=>document.querySelector('#town .town-street-line p').textContent.includes(getParty().length+' / '+PARTY_LIMIT)""")
        page.keyboard.press("ArrowDown")
        assert page.evaluate("()=>document.activeElement.dataset.screen==='association'")
        bench = "#workshop-service-menu [data-workshop-view=gear]"
        panel = page.locator("#progression-panel")
        show("training", bench)
        assert panel.is_hidden() and page.locator(bench).get_attribute("aria-expanded") == "false"
        assert page.locator("#training .workshop-greeting-line").is_visible()
        assert page.locator("#training .workshop-smith-art img").is_visible()
        page.locator(bench).focus()
        page.keyboard.press("Enter")
        assert panel.is_visible() and page.locator(bench).get_attribute("aria-expanded") == "true"
        assert page.locator("#progression-panel [data-training-character]:focus").count() == 1
        shot("training-bench", "#progression-panel")
        page.keyboard.press("Escape")
        assert panel.is_hidden() and page.locator(bench+":focus").count() == 1
        assert page.evaluate("()=>state.screen==='training'")
        click(bench)
        assert panel.is_visible() and "作業を終える" in page.locator(bench).inner_text()
        page.locator("#progression-panel [data-training-character=kotama]").focus()
        page.keyboard.press("ArrowRight")
        assert page.evaluate("""()=>!!document.activeElement.dataset.trainingCharacter &&
                          document.activeElement.dataset.trainingCharacter!=="kotama" """)
        assert page.evaluate("""()=>{
          const id=document.querySelector('#progression-panel [data-enhance]').dataset.enhance;
          const text=weaponEnhancementEffectText(itemById(id),weaponLevels[id]||0);
          return document.querySelector('#progression-panel .salon-current').textContent.includes(text)
        }""")
        click("#progression-panel [data-training-character=mage]")
        shot("training-mage", "#progression-panel [data-training-character=mage][aria-pressed=true]")
        click("#progression-panel [data-training-character=kotama]")
        page.locator("#progression-panel button[data-forge-mode=enhance]").focus()
        page.keyboard.press("ArrowRight")
        assert page.evaluate("()=>document.activeElement.dataset.forgeMode==='make'")
        page.wait_for_timeout(310)  # Let the preceding portrait transition finish.
        page.keyboard.press("Enter")
        metrics["craft_motion"] = switch_motion("#progression-panel")
        assert any("progression-grid" in entry["target"] for entry in metrics["craft_motion"])
        shot("training-craft", "#progression-panel .progression-grid>section:first-child")
        assert not page.locator("#progression-panel .progression-grid>section:last-child").is_visible()
        page.evaluate("renderProgressionPanel()")
        assert panel.is_visible() and page.locator("#progression-panel [data-forge-mode=make][aria-pressed=true]").is_visible()
        click(bench)
        assert panel.is_hidden() and page.locator(bench).inner_text() == "武器製作・強化"
        click(bench)
        assert panel.is_visible() and page.locator("#progression-panel [data-forge-mode=make][aria-pressed=true]").is_visible()
        page.wait_for_timeout(270)
        page.emulate_media(reduced_motion="reduce")
        click("#progression-panel button[data-forge-mode=enhance]")
        assert not switch_motion("#progression-panel")
        page.emulate_media(reduced_motion="no-preference")
        assert page.locator("#progression-panel .progression-grid>section:last-child").is_visible()
        page.evaluate("showScreen('training','tree')")
        assert panel.is_visible() and page.locator("#skills-service-menu").is_visible()
        assert page.locator(bench).is_hidden() and page.locator("#progression-panel .salon-forge-tabs").count() == 0
        page.evaluate("showScreen('training')")
        assert panel.is_hidden() and page.locator(bench).is_visible()
        click(bench)
        assert panel.is_visible()
        show("guild", "#guild-service-menu")
        click("#guild [data-guild-document=registration]")
        shot("guild-document", "#guild-registration-document[open]")
        dismiss()
        show("association", "#association .town-room-actions")
        assert page.locator("#economy-guild-panel").text_content() == page.locator("#association-board-object > small").text_content()
        click("#association-board-object")
        shot("board", "#economy-guild-dialog[open]")
        dismiss()
        click("#association [data-guild-document=rank]")
        shot("rank", "#guild-rank-document[open]")
        dismiss()
        if page.locator("#story-notice-button").is_visible():
            click("#story-notice-button")
            shot("notice", "#story-town-notice[open]")
            dismiss()
        show("inn", "#inn-service-menu")
        click("#inn-storage-button")
        shot("storage", "#inn-storage-dialog[open]")
        dismiss()
        show("shop", "#shop-service-menu")
        page.locator("#shop-service-menu [data-shop-service=buy]").click()
        metrics["shop_motion"] = switch_motion("#shop-items")
        assert metrics["shop_motion"]
        page.mouse.move(670, 605)
        shot("shop-buy", "#shop-items .shop-shelf")
        page.locator("#shop-category-tabs [data-category=weapon]").focus()
        page.keyboard.press("ArrowRight")
        assert page.evaluate("""()=>!!document.activeElement.dataset.category &&
                           document.activeElement.dataset.category!=="weapon" """)
        page.keyboard.press("ArrowLeft")
        assert page.evaluate("()=>document.activeElement.dataset.category==='weapon'")
        # Check both transaction paths against the game's own values. Only
        # the disposable Playwright context ever receives this test profile.
        first = "#shop-items .shop-item:not([hidden])"
        buy = first + " [data-buy-mode=store]"
        item = page.locator(buy).get_attribute("data-buy-item")
        before = page.evaluate("id=>[state.gold,inventory[id]||0,itemById(id).price]", item)
        click(buy)
        def final_balance():
            return int(page.locator("#kotama-choice-dialog .receipt-final").inner_text().replace(",", "").split()[0])
        assert final_balance()==before[0]-before[2]
        page.keyboard.press("Escape")
        assert page.evaluate("id=>[state.gold,inventory[id]||0]", item) == before[:2]
        click(buy)
        shot("shop-checkout", "#kotama-choice-dialog[open]")
        click("#kotama-choice-dialog [data-choice-accept]")
        page.wait_for_function("id=>!document.querySelector('#kotama-choice-dialog')",arg=item)
        assert page.evaluate("id=>[state.gold,inventory[id]||0]", item) == [before[0]-before[2],before[1]+1]
        if page.locator("#shop-category-tabs [data-category=ledger]").is_visible():
            click("#shop-category-tabs [data-category=ledger]")
            shot("shop-ledger", "#shop-items")
        click("#shop-service-menu [data-shop-service=sell]")
        shot("shop-sell", "#shop-items")
        click(f'#shop-items button[data-product-key="{item}"]')
        click(first + " [data-sell-row]")
        page.locator("#kotama-choice-dialog[open]").wait_for()
        assert final_balance()==before[0]-before[2]+max(1,before[2]//2)
        shot("shop-sale","#kotama-choice-dialog[open]")
        click("#kotama-choice-dialog [data-choice-accept]")
        page.wait_for_function("()=>!document.querySelector('#kotama-choice-dialog')")
        assert page.evaluate("id=>inventory[id]||0",item) == before[1]
        metrics["trade_checked"] = item
        page.set_viewport_size({"width": 1024, "height": 640})
        click("#shop-service-menu [data-shop-service=buy]")
        shot("shop-laptop", "#shop-items .shop-shelf")
        page.locator(buy).first.click(trial=True)
        page.set_viewport_size({"width": 1918, "height": 936})
        page.evaluate("""()=>{
          state.gold=600;
          for (const id of ['slime_jelly','monster_fang','monster_hide','goblin_cloth']) {
            materials[id]=4; materialObtainedTotals[id]=4;
          }
          showScreen('training');
        }""")
        page.wait_for_timeout(880)
        dismiss()
        assert panel.is_hidden() and page.locator(bench).is_visible()
        shot("forge-arrival", bench)
        click(bench)
        shot("forge", "#progression-panel")
        click("#progression-panel button[data-forge-mode=make]")
        shot("forge-recipes", "#progression-panel .progression-grid>section:first-child")
        click("#progression-panel [data-training-character=mage]")
        assert page.locator("#progression-panel button[data-forge-mode=make]").get_attribute("aria-pressed") == "true"
        page.set_viewport_size({"width": 1280, "height": 720})
        click("#progression-panel button[data-forge-mode=enhance]")
        shot("forge-compact", "#progression-panel")
        click("#progression-panel [data-training-character=kotama]")
        enhanced = page.locator("#progression-panel [data-enhance]").first.get_attribute("data-enhance")
        prior = page.evaluate("id=>[state.gold,weaponLevels[id]||0,enhancementCosts[(weaponLevels[id]||0)+1]]", enhanced)
        click("#progression-panel [data-enhance]")
        assert page.evaluate("id=>[state.gold,weaponLevels[id]||0]", enhanced) == [prior[0]-prior[2],prior[1]+1]
        click("#progression-panel button[data-forge-mode=make]")
        crafted = page.locator("#progression-panel [data-craft]").first.get_attribute("data-craft")
        # The first craft awards the weapon_smith achievement immediately.
        # Test that reward separately from the ordinary repeat craft charge.
        assert page.evaluate("()=>!achievementUnlocked.weapon_smith && !economyLedger.tab")
        reward = page.evaluate("()=>achievementDefinitions.find(a=>a.id==='weapon_smith').reward")
        metrics["craft_balances"] = []
        for bonus in [reward, 0]:
            prior = page.evaluate("""id=>{
              const recipe=recipes.find(r=>r.id===id);
              const remaining=Object.entries(recipe.needs).map(([key,n])=>[key,materials[key]-n]);
              return [state.gold,inventory[id]||0,recipe.cost,remaining];
            }""", crafted)
            click(f'#progression-panel [data-craft="{crafted}"]')
            after = page.evaluate("""id=>[state.gold, inventory[id]||0, achievementUnlocked.weapon_smith,
              Object.keys(recipes.find(r=>r.id===id).needs).map(key=>[key,materials[key]])]""", crafted)
            metrics["craft_balances"].append({"before":prior[0], "cost":prior[2], "bonus":bonus, "after":after[0]})
            assert after == [prior[0]-prior[2]+bonus, prior[1]+1, True, prior[3]], (prior, after)
        metrics["workshop_checked"] = [enhanced,crafted]
        page.set_viewport_size({"width": 1024, "height": 640})
        page.locator("#progression-panel [data-craft]").last.scroll_into_view_if_needed()
        shot("recipes-laptop", "#progression-panel")
        assert page.evaluate("""()=>{
          const nodes=document.querySelectorAll("#progression-panel [data-craft]");
          const button=nodes[nodes.length-1], box=button.getBoundingClientRect();
          return button.contains(document.elementFromPoint(box.x+box.width/2,box.y+box.height/2));
        }""")
        page.set_viewport_size({"width": 1440, "height": 900})
        page.evaluate("""()=>{
          state.gold=12;
          materials.slime_jelly=0;
          renderProgressionPanel();
          document.querySelector('#progression-panel').scrollTop=0;
        }""")
        short = page.locator('#progression-panel [data-craft="slime-rod"]')
        assert short.is_disabled()
        deficit = short.get_attribute("data-ui-disabled-reason")
        assert "スライムゼリー ×1" in deficit and "33 G" in deficit, deficit
        click("#progression-panel button[data-forge-mode=enhance]")
        shot("forge-shortage", "#progression-panel")
        upgrade = page.locator("#progression-panel [data-enhance]").first
        assert upgrade.is_disabled()
        deficit = upgrade.get_attribute("data-ui-disabled-reason")
        price = page.evaluate("()=>enhancementCosts[2]-state.gold")
        assert "スライムゼリー ×2" in deficit and f"{price} G" in deficit, deficit
        assert not errors, errors
    except Exception:
        page.screenshot(path=str(out / "salon-failure.png"))
        raise
    finally:
        (out / "salon-results.json").write_text(json.dumps({"screens": metrics, "errors": errors}, ensure_ascii=False, indent=2))
        browser.close()
