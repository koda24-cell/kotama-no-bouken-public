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

def direction(p):
    """Use real enemy, party and union resolution in an isolated encounter."""
    p.evaluate("""()=>{
      state.party=['kotama','mage','warrior','knight','healer'];
      if(isSkillRestricted(getCharacter('warrior')))equipment.warrior={weapon:null,armor:null,accessory1:null,accessory2:null};
      fieldStartEncounterBattle(['forest-goblin','goblin-scout','mushroom']);
    }""")
    p.wait_for_selector('#battle-commands [data-action=attack]')
    p.locator('#battle-speed-tab').click()
    assert p.evaluate('battleSpeed')==2
    p.evaluate("""()=>{
      window.trace={locks:[],edges:[],labels:[],scores:[],damage:[],blocks:[]};
      const host=$('battle');
      new MutationObserver(list=>{
        for(const el of list.flatMap(r=>[...r.addedNodes])){
          if(!el.matches)continue;
          if(el.matches('.incoming-lock')){
            const id=el.dataset.receiver;
            const pic=host.querySelector('[data-party-id="'+id+'"] .battle-portrait').getBoundingClientRect();
            const r=host.getBoundingClientRect();
            trace.locks.push([id,Math.round(Math.abs(parseFloat(el.style.left)+host.clientLeft+r.left-pic.left-pic.width/2)),
              Math.round(Math.abs(parseFloat(el.style.top)+host.clientTop+r.top-pic.top-pic.height/2))]);
          }
          if(el.matches('.incoming-edge'))trace.edges.push(el.dataset.receiver);
          if(el.matches('.incoming-title'))trace.labels.push(el.querySelector('strong').textContent);
          if(el.matches('.incoming-block'))trace.blocks.push(el.textContent);
          if(el.matches('.finisher-score'))trace.scores.push([Number(el.querySelector('strong').textContent),el.querySelector('span')?.textContent]);
        }
      }).observe(host,{childList:true,subtree:true});
      document.addEventListener('battle:damage:applied',e=>trace.damage.push([e.detail.targetId,e.detail.amount]));
      battleState.busy=true;battleState.actions=[];
      window.incoming=async (id,opts)=>{
        const c=getCharacter(id);
        extEmitEnemyActionStart();
        try{renderBattle();await applyPartyDamageAnimated(c,49,{sureHit:true,...opts})}
        finally{extEmitActionEnd()}
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      };
    }""")
    p.evaluate("""async()=>{
      await incoming('warrior',{normalAttack:true});
      battleState.fullGuardActive=true;
      await incoming('mage',{magic:true,element:'炎'});
      battleState.fullGuardActive=false;
      addStatus(getCharacter('healer'),'royalBarrier',{turns:2,power:100});
      await incoming('healer',{normalAttack:true});
      await incoming('mage',{statusDamage:true,element:'炎'});
    }""")
    t=p.evaluate("trace")
    print('Incoming',t,flush=True)
    assert [r[0] for r in t['locks']]==['warrior','knight']
    assert t['edges']==['warrior','knight','healer']
    assert all(max(row[1:])<4 for row in t['locks'])
    assert [r[0] for r in t['damage']]==['warrior','knight','mage']
    assert t['blocks']==['吸収']
    p.evaluate("""async()=>{
      const e=battleState.enemy;
      const forced=['棍棒','素早い突き','頭突き'];
      window.kotamaAdminBattleSettings={enemyActions:Object.fromEntries(e.members.map((m,i)=>[m.id,forced[i]])),enemyTargetId:'kotama'};
      extEmitEnemyActionStart();
      try{await enemyTurn()}finally{extEmitActionEnd()}
      trace.damage=[];
      const a={actor:'warrior',type:'union',partner:'kotama'};
      for(const c of getParty()){
        c.hp=effectiveStats(c).maxHp;
        battleState.unionGauges[c.id]=unionSkills[c.id].requiredHits;
      }
      battleState.actions=[a];battleState.actingIds=[a.actor];renderBattle();
      extEmitActionStart(extActionInfo(a));
      try{await extExecutePartyAction(a)}finally{extEmitActionEnd()}
    }""")
    t=p.evaluate("trace")
    print('Attack names and union hits',t,flush=True)
    assert t['labels']==['棍棒','素早い突き','頭突き']
    values=[r[1] for r in t['damage']]
    assert len(values)==4 and [r[0] for r in t['scores']]==values
    assert t['scores'][-1][1]=='計 '+str(sum(values))
    p.wait_for_selector('.finisher-score,.art-air,.incoming-lock,.incoming-edge',state='detached')
    p.evaluate("""async()=>{
      uiEffects='reduced';document.body.removeAttribute('data-city-motion');
      trace.locks=[];trace.edges=[];
      await incoming('mage',{normalAttack:true});
    }""")
    assert p.evaluate("!trace.locks.length&&!trace.edges.length&&!document.querySelector('.art-air')")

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

def regalia(p,stage):
    """Real floor bosses, skip controls, the OS preference and a group KO."""
    p.set_viewport_size(dict(width=900 if stage==1 else 1280,height=720))
    name,skill=('ヴェルディア','氷爪') if stage==1 else ('クリスタリア','氷刃')
    p.evaluate("""n=>{
      state.maxUnlockedStage=2;fieldState.area=n;fieldState.floor=2;
      for(const ev of stageEvents)eventRead[ev.id]=true;
      battleSpeed=n===1?2:1;syncBattleSpeedUI();
      window.observed={shades:[],fallen:[],seals:0};
      new MutationObserver(changes=>{
        for(const node of changes.flatMap(r=>[...r.addedNodes])){
          if(node.classList?.contains('regalia-shade'))observed.shades.push(node.dataset.technique);
          if(node.classList?.contains('regalia-fall'))observed.fallen.push(node.dataset.target);
          if(node.classList?.contains('regalia-seal'))observed.seals++;
        }
      }).observe($('battle'),{childList:true,subtree:true});
      startBattle(n);
    }""",stage)
    p.wait_for_selector('#boss-warning-overlay.regalia')
    assert p.evaluate("""([name,ms])=>{
      const la=$('boss-warning-overlay'),pic=la.querySelector('.regalia-image');
      return la.querySelector('strong').textContent===name&&
        pic.getAnimations().some(a=>a.effect.getTiming().duration===ms)&&
        $('battle-commands').inert;
    }""",[name,900 if stage==1 else 1800])
    if stage==1:
        p.keyboard.press("Enter")
    else:
        p.mouse.click(820,340)
    p.wait_for_function("!battleState.busy&&!$('battle-commands').inert&&!$('boss-warning-overlay')")
    assert p.evaluate("!battleState.actions.filter(Boolean).length")
    p.wait_for_function("document.querySelector('#battle-enemy img')?.naturalWidth>0")
    p.evaluate("""async skill=>{
      const e=battleState.enemy;battleState.busy=true;
      window.kotamaAdminBattleSettings={enemyActions:{[e.id||e.fieldEnemyId||e.name]:skill},enemyTargetId:'warrior'};
      extEmitEnemyActionStart();
      try{await enemyTurn()}finally{extEmitActionEnd();renderBattle()}
      if(e.members){
        battleState.turnCount=2;
        extEmitEnemyActionStart();
        try{await enemyTurn()}finally{extEmitActionEnd();renderBattle()}
      }
    }""",skill)
    assert p.evaluate('observed.shades')==[skill]
    if stage==1:
        assert p.evaluate("battleState.enemy.members.length")>1
        p.wait_for_function("document.querySelector('#battle-enemy [data-enemy-id=verdilia] img')?.naturalWidth>0")
    p.evaluate("""()=>{
      const e=battleState.enemy;
      const unit=e.members?.[0]||e;
      const amount=unit.hp;unit.hp=0;
      extEmitDamage(e.members?unit.id:'enemy','enemy',amount,{hpAfter:0,ko:true});
      e.hp=enemyHpTotal(e);renderBattle();
    }""")
    observed=p.evaluate('observed')
    print(name,observed,flush=True)
    assert observed['fallen']==(['verdilia'] if stage==1 else ['enemy'])
    assert observed['seals']==(0 if stage==1 else 1)
    if stage==1:
        assert p.evaluate("enemyHpTotal(battleState.enemy)>0 && !battleState.stageFinished")
    else:
        p.evaluate("""async()=>{battleEmit('end',{result:'win'});await playEnemyDefeatAnimation()}""")
        assert p.locator(".battle-arena.enemy-defeated").count()==1
    p.wait_for_function("!document.querySelector('.regalia-fall,.regalia-seal,.regalia-shade,.art-air')")
    p.evaluate("""()=>{uiEffects='reduced';document.body.removeAttribute('data-city-motion')}""")
    assert p.evaluate("!battleRegalia.curtain($('stage-transition'))&&!battleRegalia.land()")


def results(p):
    def collect(expr):
        p.evaluate("()=>{window.lootAction="+expr+"}")
        p.wait_for_selector('#field-dialog:not([hidden])')
        p.wait_for_function("!!fieldDialogAdvance")
        seen = p.locator(".laurel-find").all_inner_texts()
        p.evaluate("()=>{fieldActionPressed()}")
        # A companion may speak after opening a chest. Only the first line carries the award.
        p.wait_for_function("()=>$('field-dialog').hidden||!!fieldDialogAdvance")
        if not p.evaluate("$('field-dialog').hidden"):
            assert not p.locator(".laurel-find").count()
            p.evaluate("()=>{fieldActionPressed()}")
        p.wait_for_function("$('field-dialog').hidden")
        assert not p.locator(".laurel-find").count()
        return "".join(seen)

    box="fieldOpenChest({key:'chest:qa',reward:{gold:45,item:'potion',count:2,material:'slime_jelly'}})"
    p.evaluate("fieldState.flags['chest:first-opened']=true")
    message=collect(box)
    assert all(word in message for word in ["回復薬","×2","スライムゼリー","45 G"]),message
    assert not collect(box)
    assert p.evaluate("[inventory.potion,materials.slime_jelly]")==[5,3]
    point="fieldGather({key:'gather:qa',gatherKind:'take',gatherDef:{uses:1}})"
    assert '×' in collect(point)
    assert not collect(point)
    print("PASS grants and cleanup",flush=True)

    p.evaluate("""()=>{fieldStartEncounterBattle(['forest-goblin','goblin-scout','mushroom'])}""")
    p.wait_for_selector("#battle-commands [data-action=attack]")
    p.evaluate("""async()=>{
      for(const [i,c] of getParty().entries()){
        characterLevels[c.id]=i===2?LEVEL_CAP:1; levelExp[c.id]=0;
        c.hp=i===1?0:effectiveStats(c).maxHp;
      }
      battleState.enemy.hp=0;
      for(const m of battleState.enemy.members)m.hp=0;
      battleState.busy=true;
      window.oldPoints=trainingPoints.kotama||0;
      await finishStage();
      window.snapshot=()=>JSON.stringify([state.gold,characterLevels,levelExp,trainingPoints,materials,inventory]);
      window.saved=snapshot();
    }""")
    p.wait_for_selector("dialog.laurels[open]")
    assert p.evaluate("!reducedCityMotion() && $('victory-screen').getAnimations({subtree:true}).some(a=>a.effect.getTiming().duration>200)")
    p.wait_for_function("document.querySelector('.victory-primary').textContent==='迷宮へ戻る'")
    assert p.locator(".laurel-ally").count()==5
    assert p.locator(".fallen .laurel-up").inner_text()=="戦闘不能"
    assert p.locator(".laurel-exp").get_by_text("MAX").count()==1
    points=p.evaluate("trainingPoints.kotama-oldPoints")
    assert points>3 and '＋'+str(points) in p.locator(".laurel-caption").inner_text()
    p.locator(".laurel-ally").nth(1).click()
    assert p.locator(".laurel-caption").is_visible()
    assert p.evaluate("snapshot()===saved")
    p.wait_for_timeout(480)
    p.locator(".victory-primary").click()
    p.wait_for_function("state.screen==='field'&&!document.querySelector('#victory-screen')")
    print("PASS actual encounter, points, cap, KO, selection and return",flush=True)

    # Replay a display snapshot with known values to exercise reduced motion and rapid advance.
    p.evaluate("""()=>{
      window.calls=0;window.nextStage=()=>{calls++};
      window.sample=()=>showVictoryResult({members:getParty().map(c=>({
        id:c.id,name:c.name,active:true,from:3,to:5,before:66,after:7,gained:142,ko:false
      }))},[1,2].map(count=>({id:'slime_jelly',name:'スライムゼリー',count})));
      battleSpeed=2;
      sample();
    }""")
    p.keyboard.press("Enter")
    p.keyboard.press("Enter")
    assert p.evaluate("calls===0&&$('victory-screen').open")
    assert p.locator(".victory-loot").count()==1 and "×3" in p.locator(".victory-loot").inner_text()
    p.locator(".victory-loot").focus()
    p.keyboard.press("Enter")
    assert "所持数" in p.locator(".laurel-caption").inner_text()
    assert p.evaluate("calls===0")
    p.wait_for_timeout(360)
    p.evaluate("()=>{const b=document.querySelector('.victory-primary');b.click();b.click()}")
    p.wait_for_function("calls===1&&!$('victory-screen')")
    p.evaluate("()=>{uiEffects='reduced';sample()}")
    assert p.evaluate("""()=>!$('victory-screen').getAnimations({subtree:true}).length &&
      document.querySelector('.laurel-caption').innerText.includes('＋6')""")
    p.keyboard.press("Enter")
    p.wait_for_function("calls===2&&!$('victory-screen')")
    p.set_viewport_size(dict(width=800,height=600))
    p.evaluate("sample()")
    assert p.locator("#victory-screen .victory-content").count()==1
    print("PASS skip, repeat, keyboard, loot, reduced and narrow display",flush=True)


with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE"),args=["--disable-dev-shm-usage","--mute-audio"])
    tests=["walk"] if os.getenv("KOTAMA_ALL_ROUTES")=="1" else ["menus","walk"]
    if os.getenv("KOTAMA_RESULTS_QA")=="1":
        tests=["results"]
    for test in (["boss1","boss2","direction","arts"] if os.getenv("KOTAMA_ARTS_QA")=="1" else tests):
        p=b.new_page(viewport=dict(width=1366,height=768),locale="ja-JP",reduced_motion="reduce")
        p.route("**/*",local)
        p.on("pageerror",lambda e: errors.append(str(e)))
        p.set_default_timeout(13000)
        try:
            start(p)
            if test=="results":
                results(p)
            elif test=="menus":
                menus(p)
            elif test.startswith("boss"):
                regalia(p,int(test[-1]))
            elif test=="direction":
                direction(p)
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
