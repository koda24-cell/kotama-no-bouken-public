"""Offline gameplay checks. Stub only WebGL and audio for the CI worker."""
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
out = Path("atelier-qa")
out.mkdir(exist_ok=True)
base = os.getenv("KOTAMA_TEST_SITE", "http://127.0.0.1:8765")
errors = []

def local(route):
    url = urlparse(route.request.url)
    if url.hostname != "127.0.0.1" or route.request.resource_type == "media":
        return route.abort()
    if url.path == "/field/field-3d-view.js":
        return route.fulfill(status=200, content_type="application/javascript", body="")
    return route.continue_()

def start(page):
    page.goto(base + "/?skipOpening=1", wait_until="domcontentloaded")
    page.wait_for_function("()=>document.body.dataset.screen==='home'")
    page.evaluate("""()=>{
      $('bgm-toggle').checked=$('se-toggle').checked=false;
      fieldState.flags[TOWN_INTRO.complete]=true;
      state.firstStageStarted=true;
      state.party=['kotama','warrior','knight','mage','healer'];
      eventRead['forest-intro']=true;
      for(const key of ['prologue','a1-enter','story-6f-first-gate','story-6f-first-tracks']) fieldState.flags[key]=true;
      inventory.potion=3; inventory['return-scroll']=1;materials.slime_jelly=2;
      window.KotamaField3D={active:()=>true,build:()=>{},frame:()=>{},input:()=>{}};
      showScreen('home');fieldEnterArea(1,{fromHome:true});
    }""")
    page.evaluate("()=>{window.Kotama3DLoading?.hide();cancelAnimationFrame(fieldRaf);fieldRaf=null}")
    page.wait_for_function("()=>field3DInputReady()&&!fieldState.lock")

def menus(p):
    def shot(name):
        p.wait_for_timeout(600)
        p.screenshot(path=out/f"expedition-{name}.png")
    def tab(name):
        p.locator(f"#field-inventory-{name}-tab").click()
    assert p.evaluate("()=>!reducedCityMotion()")
    p.evaluate("()=>{window.renderCount=0;window.KotamaField3D.frame=()=>renderCount++}")
    def expect_frame(count):
        assert p.evaluate("()=>{renderCount=0;fieldRender();return renderCount}") == count
    expect_frame(1)
    p.keyboard.press("i")
    p.locator("#field-inventory-dialog[open]").wait_for()
    expect_frame(0)
    assert p.evaluate("""()=>{
      const figure=document.querySelector(".nocturne-item figure");
      return parseFloat(getComputedStyle(figure,"::after").animationDuration)>.5;
    }""")
    assert p.evaluate("""()=>{
      const dialog=$('field-inventory-dialog'),tabs=dialog.querySelectorAll(":scope>nav button");
      for(let i=0;i<15;i++) tabs[i%7].click();
      return dialog.dataset.menuTab==="field-inventory-items-tab"&&dialog.querySelectorAll(".ledger-flight").length===1;
    }""")
    p.wait_for_function("!document.querySelector('.ledger-flight')")
    p.locator(".nocturne-filters button").first.click()
    tiles=p.locator(".nocturne-grid [data-item-detail]:visible")
    tiles.first.click()
    p.keyboard.press("ArrowRight")
    assert tiles.nth(1).get_attribute("aria-pressed")=="true"
    p.keyboard.press("ArrowDown")
    assert tiles.nth(4).get_attribute("aria-pressed")=="true"
    assert p.locator(".pack-weight").count()==1
    p.locator(".nocturne-filters button").nth(2).click()
    p.locator("[data-item-detail]",has_text="回復薬").click()
    assert "30" in p.locator(".nocturne-item").inner_text()
    shot("items")
    p.locator("[data-discard]").click()
    p.locator("#kotama-choice-dialog [data-choice-cancel]").click()
    assert p.evaluate("inventory.potion") == 3
    p.locator("[data-discard]").click()
    p.locator("#kotama-choice-dialog [data-choice-accept]").click()
    p.wait_for_function("inventory.potion===2")
    assert p.locator(".nocturne-item h3").inner_text()=="回復薬"
    p.locator(".nocturne-return").click()
    p.keyboard.press("Escape")
    assert p.evaluate("inventory['return-scroll']") == 1
    p.keyboard.press("ArrowRight")
    p.locator("#field-status-detail").wait_for()
    p.locator("[data-face=knight]").click()
    assert p.locator("#field-status-character").input_value()=="knight"
    shot("profile")
    tab("training")
    assert p.locator("#progression-panel [data-chart]").get_attribute("data-hero")=="knight"
    p.locator("[data-face=healer]").click()
    assert p.locator("#progression-panel [data-chart]").get_attribute("data-hero")=="healer"
    shot("chart")
    p.evaluate("()=>{getCharacter('kotama').hp-=20}")
    tab("skills")
    assert p.locator("#field-skill-actor").input_value()=="healer"
    p.locator("[data-face=kotama]").click()
    p.locator(".ledger-helper").click()
    assert p.locator("#field-skill-actor").input_value()=="healer"
    before=p.evaluate("[getCharacter('kotama').hp,getCharacter('healer').sp]")
    p.locator("#field-skill-options button:enabled").first.click()
    after=p.evaluate("[getCharacter('kotama').hp,getCharacter('healer').sp]")
    assert after[0]>before[0] and after[1]<before[1]
    tab("formation")
    pos=p.evaluate("kotamaBattleExportRows().kotama")
    p.locator("[data-field-slot]",has_text="コタマ").click()
    p.locator("[data-field-slot]",has_text="空き枠").first.click()
    assert p.evaluate("kotamaBattleExportRows().kotama")!=pos
    assert p.locator(".ledger-land").count()==1
    assert p.evaluate("document.activeElement.matches('[data-field-slot]')")
    p.keyboard.press("ArrowUp")
    assert p.evaluate("document.activeElement.dataset.fieldRow==='front'")
    shot("formation")
    tab("settings")
    assert p.locator(".field-audio-volume input").count()==2
    for width,height in [(1366,768),(1024,600),(844,390),(390,844)]:
        p.set_viewport_size(dict(width=width,height=height))
        for key in ["items","status","skills","formation","training","mission","settings"]:
            tab(key)
            p.wait_for_timeout(440)
            assert p.evaluate("""()=>{
              const dlg=$('field-inventory-dialog'),box=$('field-inventory-list');
              return box.clientWidth>0&&box.clientHeight>0&&dlg.scrollWidth<=dlg.clientWidth+1&&dlg.scrollHeight<=dlg.clientHeight+1
            }"""), (width,key)
    p.set_viewport_size(dict(width=1366,height=768))
    p.keyboard.press("Escape")
    p.wait_for_function("!fieldState.lock")
    assert p.locator("#training #progression-panel").count()==1
    p.keyboard.press("m")
    p.wait_for_function("fieldState.mapOpen")
    expect_frame(0)
    p.keyboard.press("m")
    p.wait_for_function("!fieldState.mapOpen")
    expect_frame(1)
    p.evaluate("()=>{for(let i=0;i<4;i++)fieldTryStep(fieldArea(),'up')}")
    p.wait_for_function("!!fieldChoiceState")
    shot("choice")
    p.evaluate("""async()=>{fieldChoiceState.done(0);
      for(let i=0;i<160&&fieldState.lock;i++){
        if(fieldDialogTyping||fieldDialogAdvance)fieldActionPressed();
        await new Promise(r=>setTimeout(r,12));
      }
    }""")
    p.wait_for_function("!fieldState.lock")
    p.locator("#exp-clue").click()
    assert p.locator(".nocturne-journal article").count()==1
    shot("records")
    before=p.evaluate("JSON.stringify([fieldState.flags,fieldState.turn,fieldState.lock])")
    p.locator(".nocturne-journal button").first.click()
    p.keyboard.press("ArrowRight")
    assert "かかと" in p.locator(".bell-reader p").inner_text()
    for w,h in [(390,844),(844,390),(1366,768)]:
        p.set_viewport_size(dict(width=w,height=h))
        assert p.evaluate("()=>{const d=document.querySelector('.bell-reader');return d.open&&d.scrollWidth<=d.clientWidth+1}")
    p.keyboard.press("ArrowLeft")
    p.keyboard.press("Escape")
    p.wait_for_selector(".bell-reader",state="detached")
    assert p.evaluate("$('field-inventory-dialog').open && document.activeElement.matches('.nocturne-journal button')")
    assert p.evaluate("JSON.stringify([fieldState.flags,fieldState.turn,fieldState.lock])")==before
    print("PASS memory, layout and keyboard return",flush=True)
    p.locator("#field-return-to-exploration").click()
    p.wait_for_function("!fieldState.lock")
    p.evaluate("""()=>fieldStartEncounterBattle(["forest-goblin","goblin-scout","mushroom"])""")
    p.wait_for_function("document.querySelectorAll('#battle-party [role=meter]').length===15")
    assert p.evaluate("""()=>{
      const pics=[...$('battle-enemy').querySelectorAll('.enemy-group-unit > img')];
      renderBattle();
      return pics.length===3&&pics.every(pic=>pic.isConnected);
    }""")
    shot("battle")
    assert p.evaluate("document.documentElement.scrollHeight<=innerHeight+1")
    p.locator("#battle-commands [data-action=skill]").click()
    first=p.locator("#battle-commands [data-skill]:enabled").first
    before=p.evaluate("currentActor().sp")
    first.hover()
    p.wait_for_selector(".art-spend")
    assert first.evaluate("""b=>{
      const c=currentActor(),skill=getCharacterSkills(c).find(s=>s.id===b.dataset.skill);
      return document.querySelector('.art-cost').textContent==='SP '+c.sp+' → '+(c.sp-battleArtCost(c,skill));
    }""")
    assert p.evaluate("currentActor().sp")==before
    shot("combat-skill")
    p.evaluate("""()=>{
      window.hits=[];window.hitPositions=[];
      new MutationObserver(entries=>{
        for(const added of entries.flatMap(e=>[...e.addedNodes])){
          if(!added.dataset?.hitUnit||!added.isConnected)continue;
          const host=$("battle-enemy"),frame=host.getBoundingClientRect();
          const unit=[...host.querySelectorAll("[data-enemy-id]")].find(n=>n.dataset.enemyId===added.dataset.hitUnit);
          if(!unit)continue;
          const image=(unit.querySelector("img")||unit).getBoundingClientRect();
          if(image.width) hitPositions.push(Math.abs(frame.left+frame.width*parseFloat(added.style.left)/100-image.left-image.width/2));
        }
      }).observe($("battle-enemy"),{childList:true,subtree:true});
      document.addEventListener('battle:damage:applied',e=>hits.push(e.detail.side));
      document.addEventListener('battle:turn:end',()=>hits.push('end'));
    }""")
    for i in range(5):
        p.locator("#battle-commands "+("[data-skill]:enabled" if i==0 else "[data-action=attack]")).first.click()
        target=p.locator("#battle-commands [data-enemy-target]")
        if target.count():
            if target.count()>=3:
                target.nth(2).focus()
                p.wait_for_selector(".enemy-group-unit.target-highlight .bt-sighting")
                assert p.locator(".bt-sighting").count()==1
                assert p.locator(".bt-sighting").evaluate("el=>el.parentNode.dataset.enemyId")==target.nth(2).get_attribute("data-enemy-target")
            target.first.click()
            assert not p.locator(".bt-sighting").count()
    p.wait_for_function("hits.includes('end')", timeout=50000)
    assert p.evaluate("hits.length>1")
    print("Turn",p.evaluate("[hits, hitPositions]"),flush=True)
    assert p.evaluate("hitPositions.every(x=>x<8)")
    assert not p.locator(".art-cost,.art-spend").count()

def arts(p):
    """Exercise cut-in layout and cleanup separately from combat resolution."""
    p.evaluate("""()=>fieldStartEncounterBattle(['forest-goblin','goblin-scout','mushroom'])""")
    p.wait_for_selector('#battle-commands [data-action=attack]')
    p.locator('#battle-speed-tab').click()
    assert p.evaluate('battleSpeed')==2
    for width,height in [(1280,720),(900,600)]:
        p.set_viewport_size(dict(width=width,height=height))
        names=p.evaluate("""async()=>{
          const shown=[];
          for(const id of ['kotama','knight','warrior','healer','mage','assassin','samurai','gunner','highlander','princess','reaper']){
            const cast=[getCharacter(id)];
            if(id==='warrior')cast.push(getCharacter('kotama'));
            const playing=showUnionCutin(unionSkills[id],cast);
            await Promise.resolve();
            const layer=document.querySelector('.art-cinema');
            const title=layer?.querySelector('strong');
            if(!title||layer.dataset.voice!==id||title.textContent!==unionSkills[id].name)throw Error(id+' title');
            if(layer.querySelectorAll('.art-figure img').length!==cast.length)throw Error(id+' cast');
            if(title.offsetWidth>layer.querySelector('.art-verse').clientWidth+1)throw Error(id+' width');
            if(!layer.getAnimations({subtree:true}).length)throw Error(id+' motion');
            await playing;
            if(document.querySelector('.art-cinema,.arts-running'))throw Error(id+' cleanup');
            shown.push(title.textContent);
          }
          return shown;
        }""")
        print("UNION",width,names,flush=True)
    assert p.evaluate("""async()=>{
      uiEffects='reduced';
      document.body.removeAttribute('data-city-motion');
      const playing=showUnionCutin(unionSkills.kotama,[getCharacter('kotama')]);
      await Promise.resolve();
      const layer=document.querySelector('.art-cinema');
      const still=layer && !layer.getAnimations({subtree:true}).length;
      await playing;
      return still && !document.querySelector('.art-cinema');
    }""")

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE"),args=["--disable-dev-shm-usage","--mute-audio"])
    tests=["walk"] if os.getenv("KOTAMA_ALL_ROUTES")=="1" else ["menus","walk"]
    for test in (["arts"] if os.getenv("KOTAMA_ARTS_QA")=="1" else tests):
        p=b.new_page(viewport=dict(width=1366,height=768),locale="ja-JP",reduced_motion="reduce")
        p.route("**/*",local)
        p.on("pageerror",lambda e: errors.append(str(e)))
        p.set_default_timeout(13000)
        try:
            start(p)
            if test=="menus":
                menus(p)
            elif test=="arts":
                arts(p)
            else:
                for result in p.evaluate((root/"verify.js").read_text(),os.getenv("KOTAMA_ALL_ROUTES")=="1"):
                    print(result,flush=True)
            assert not errors, errors
            print("PASS",test,flush=True)
        except Exception:
            print("Errors",errors)
            p.screenshot(path=out/f"expedition-{test}-failure.png")
            raise
        finally:
            p.close()
    b.close()
