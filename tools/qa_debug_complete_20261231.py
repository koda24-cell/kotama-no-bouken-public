import json, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path("debug-qa");out.mkdir(exist_ok=True)
report={}; errors=[]
def shot(p,name):p.screenshot(path=str(out/name),timeout=25000)
with sync_playwright() as play:
 browser=play.chromium.launch(headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"])
 p=browser.new_page(viewport={"width":1366,"height":768}, device_scale_factor=1, locale="ja-JP")
 p.set_default_timeout(12000)
 p.on("pageerror",lambda e:(errors.append(str(e)), print("page error",e,flush=True)))
 def ev(s):return p.evaluate(s)
 def click(s):
  if ev("()=>state.screen==='field'||state.screen==='battle'"):
   # SwiftShader can monopolize compositor scheduling in the CI runner. Check
   # actual rendered visibility/enablement, then invoke the same DOM event.
   result=p.evaluate("""s=>{const b=document.querySelector(s);if(!b)return {error:'missing'};const r=b.getBoundingClientRect(),c=getComputedStyle(b);if(b.hidden||b.disabled||c.display==='none'||c.visibility==='hidden'||r.width<=0||r.height<=0)return {error:'not interactive',id:b.id,display:c.display,hidden:b.hidden,width:r.width,height:r.height};b.click();return {clicked:true}}""",s)
   assert result.get('clicked'),(s,result)
  else:p.locator(s).click()
 def tab(t):click('[data-admin-tab="'+t+'"]')
 def openpanel():
  click('#public-dev-button')
  p.wait_for_function("()=>document.querySelector('#public-dev-panel')?.open",timeout=45000)
 try:
  p.goto("http://127.0.0.1:8765/",wait_until="domcontentloaded",timeout=60000)
  p.wait_for_function("()=>typeof showScreen==='function'&&typeof fieldState!=='undefined'&&typeof KotamaDialogue!=='undefined'",timeout=30000)
  p.wait_for_timeout(600)
  ev("""()=>{const d=document.querySelector('#opening-movie-dialog');if(d.open)d.close();state.party=['kotama','warrior','knight','mage','healer'];state.gold=120;state.firstStageStarted=true;showScreen('home');persistAutoSave();}""")
  p.wait_for_timeout(600)
  savekeys="()=>Object.fromEntries(Object.keys(localStorage).filter(k=>/save|suspend/i.test(k)).map(k=>[k,localStorage.getItem(k)]))"
  before=ev(savekeys)
  assert before.get('fantasyRpgSave')
  click('#public-dev-button')
  p.get_by_role('button',name='開始する',exact=True).click()
  p.wait_for_function("()=>document.querySelector('#public-dev-panel')?.open",timeout=45000)
  report['session']=ev("()=>({active:window.kotamaPreviewDebugActive,public:window.kotamaPublicDebugActive,saveAllowed:gameSaveEntryAllowed()})")
  assert report['session']=={'active':True,'public':True,'saveAllowed':False}
  p.locator('#dev-gold').fill('5000');click('[data-dev-action=gold]')
  assert ev("()=>state.gold") == 5120
  report['gold']=5120
  assert p.locator('#dev-item option').count()>0
  iid=p.locator('#dev-item').input_value()
  prior=ev("()=>inventory["+json.dumps(iid)+"]||0")
  click('[data-dev-action=item]')
  assert ev("()=>inventory["+json.dumps(iid)+"]||0")>prior
  report['item']=iid
  assert p.locator('#dev-material option').count()>0
  mid=p.locator('#dev-material').input_value()
  prior=ev("()=>materials["+json.dumps(mid)+"]||0")
  click('[data-dev-action=material]')
  assert ev("()=>materials["+json.dumps(mid)+"]||0")>prior
  report['material']=mid
  click('[data-quick-mode=infiniteResources]')
  assert ev("()=>adminInfiniteResources()")
  click('[data-quick-mode=oneHitKill]')
  assert ev("()=>window.kotamaAdminBattleSettings.oneHitKill")
  report['cheat_toggles']=True
  click('[data-dev-action=jobs]')
  report['job_unlock']=ev("()=>characters.filter(c=>KotamaReleaseScope.jobAllowed(c.id)).every(extIsJobAvailable)")
  assert report['job_unlock']
  shot(p,'quick.png')
  p.set_viewport_size({"width":844,"height":390});p.wait_for_timeout(200)
  report['mobile_panel']=ev("()=>{const e=document.querySelector('#public-dev-panel'),r=e.getBoundingClientRect();return r.left>=-1&&r.right<=innerWidth+1&&r.top>=-1&&r.bottom<=innerHeight+1&&e.scrollHeight>=e.clientHeight}")
  assert report['mobile_panel'];shot(p,'mobile.png')
  p.set_viewport_size({"width":1366,"height":768})
  tab('player');p.locator('[data-level-input=kotama]').fill('12');click('[data-admin-level=kotama][data-delta="0"]')
  assert ev("()=>characterLevels.kotama")==12
  report['level']=12;shot(p,'player.png')
  tab('progress');report['floor_options']=ev("()=>[...document.querySelectorAll('#public-dev-floor option')].map(e=>e.value)")
  assert report['floor_options']==list('123456')
  flag=p.locator('#dev-flag').input_value();old=ev("()=>!!fieldState.flags["+json.dumps(flag)+"]")
  click('[data-dev-action=flag]');assert ev("()=>!!fieldState.flags["+json.dumps(flag)+"]")!=old
  click('[data-dev-action=flag]') # restore fixture flag
  report['flag_toggle']=True;shot(p,'progress.png')
  tab('encounter')
  report['encounter_options']=p.locator('[data-admin-enemy]').count()
  assert report['encounter_options']>0
  click('#admin-disable-random');click('#admin-force-next')
  assert ev("()=>window.kotamaAdminEncounterSettings.disableRandom&&window.kotamaAdminEncounterSettings.forceNext")
  click('#admin-force-next')
  click('[data-admin-enemy]:first-of-type') if p.locator('[data-admin-enemy]').count()==1 else p.locator('[data-admin-enemy]').first.click()
  assert ev("()=>Object.values(window.kotamaAdminEncounterSettings.selected).some(n=>n>0)")
  shot(p,'encounter.png')
  # The real field transition and encounter handler are used, not a synthetic battle.
  tab('progress');p.locator('#public-dev-floor').select_option('2');click('[data-dev-action=move]')
  p.wait_for_function("()=>state.screen==='field'&&!fieldState.lock&&!document.body.hasAttribute('data-first-field-cover')",timeout=50000)
  print('field reached',flush=True)
  report['field_move']=ev("()=>({area:fieldState.area,floor:fieldState.floor})")
  assert report['field_move']['area']==1 and report['field_move']['floor']==1
  # Check a field transition after associated narrative UI has finished.
  # Let the real close handler and observer re-enable the development button.
  if ev("()=>!!activeEvent"):
   ev("()=>closeStoryEvent(true)")
  if ev("()=>!!document.body.hasAttribute('data-narrator-map-bridge')"):
   p.wait_for_function("()=>!document.body.hasAttribute('data-narrator-map-bridge')",timeout=45000)
  p.wait_for_function("()=>!document.querySelector('#public-dev-button').hidden",timeout=25000)
  openpanel();tab('progress');click('[data-dev-action=map]')
  print('map control clicked',flush=True)
  report['map_revealed']=ev('()=>fieldExplored(fieldArea()).every(x=>x===1)');assert report['map_revealed']
  tab('encounter');click('#admin-encounter-launch')
  p.wait_for_function("()=>state.screen==='battle'&&!battleState.busy&&!battleState.stageFinished",timeout=45000)
  print('battle reached',flush=True);openpanel();tab('battle');shot(p,'battle.png')
  st=p.locator('[data-admin-stat=attack][data-admin-character=kotama]')
  p.evaluate("()=>{const e=document.querySelector('[data-admin-stat=attack][data-admin-character=kotama]');e.value='777';e.dispatchEvent(new Event('change',{bubbles:true}));}")
  assert ev("()=>effectiveStats(getCharacter('kotama')).attack")==777
  report['ally_attack']=777
  p.evaluate("()=>document.querySelector('[data-admin-enemy-stat=hp]').value='25'");click('#admin-enemy-stat-apply')
  assert ev("()=>{const e=battleState.enemy;return (e.members||[e]).some(x=>x.hp===25)}")
  report['enemy_hp']=25
  enabled=p.locator('[data-admin-union-max]:not([disabled])')
  if enabled.count():
   uid=enabled.first.get_attribute('data-admin-union-max');click('[data-admin-union-max="'+uid+'"]')
   assert ev("()=>battleState.unionGauges["+json.dumps(uid)+"]===unionSkills["+json.dumps(uid)+"].requiredHits")
   report['union_max']=uid
  ev("()=>document.querySelector('#admin-enemy-stat-apply').scrollIntoView({block:'center'})");shot(p,'battle-editor.png')
  ev("()=>persistAutoSave()")
  assert ev(savekeys)==before
  report['save_unchanged']=True
  report['page_errors']=errors
  assert not errors,errors
  report['passed']=True
 except Exception as e:
  report['passed']=False;report['error']=str(e);report['traceback']=traceback.format_exc();report['page_errors']=errors;report['diagnostic']=ev("()=>({screen:state.screen,lock:fieldState.lock,activeEvent:activeEvent?.id||null,bodyAttrs:[...document.body.attributes].map(x=>x.name),button:document.querySelector('#public-dev-button')?.outerHTML,buttonDisplay:getComputedStyle(document.querySelector('#public-dev-button')).display,dialogs:[...document.querySelectorAll('dialog[open]')].map(e=>e.id)})");print(report.get('diagnostic'),flush=True);print(report['traceback'],flush=True)
  try:shot(p,'failure.png')
  except:pass
 finally:
  (out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
  browser.close()
 print(json.dumps(report,ensure_ascii=False),flush=True)
 assert report['passed']
