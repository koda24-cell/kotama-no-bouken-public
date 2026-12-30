import json,time,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path("dialogue-qa");out.mkdir(exist_ok=True)
report={}
def shot(p,n):p.screenshot(path=str(out/n),timeout=25000)
with sync_playwright() as play:
 browser=play.chromium.launch(headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"])
 p=browser.new_page(viewport={"width":1366,"height":768},device_scale_factor=1,locale="ja-JP")
 p.set_default_timeout(10000)
 p.on("pageerror",lambda e:print("page error",e,flush=True))
 try:
  p.goto("http://127.0.0.1:8765/",wait_until="domcontentloaded",timeout=60000)
  p.wait_for_function("()=>typeof showScreen==='function'&&typeof fieldState!=='undefined'&&typeof KotamaDialogue!=='undefined'",timeout=30000)
  p.wait_for_timeout(800)
  # Test-only initialized party, not a production save. Actual UI handlers,
  # real backgrounds and dialogs; do not fake the rendering or overwrite a real save.
  p.evaluate("""()=>{const d=document.querySelector('#opening-movie-dialog');if(d.open)d.close();state.party=['kotama','warrior','knight','mage','healer'];state.gold=120;showScreen('home');}""")
  p.wait_for_timeout(600)
  p.locator('#home-service-menu [data-screen="guild"]').click()
  p.wait_for_function("()=>document.body.dataset.screen==='guild'")
  p.wait_for_timeout(850)
  for _ in range(8):
   if not p.locator('#npc-talk-dialog').evaluate('e=>e.open'):break
   p.locator('#npc-talk-dialog [data-npc-next]').click()
   p.wait_for_timeout(160)
  assert not p.locator('#npc-talk-dialog').evaluate('e=>e.open')
  p.locator('#guild-service-menu [data-screen="formation"]').first.click()
  p.wait_for_function("()=>document.body.dataset.screen==='formation'")
  p.locator('#formation-done').click()
  p.wait_for_function("()=>document.body.dataset.screen==='guild'")
  p.wait_for_timeout(1350)
  report["recruitment_no_dialog"]=p.evaluate("()=>!document.querySelector('#npc-talk-dialog').open&&document.querySelector('#story-event').hidden")
  assert report["recruitment_no_dialog"]
  shot(p,"recruitment-return.png")
  p.locator('#guild-service-menu [data-npc-talk="serina"]').click()
  p.locator('#npc-talk-dialog[open]').wait_for()
  p.wait_for_timeout(500)
  p.locator('#npc-talk-dialog [data-npc-next]').click()
  p.wait_for_timeout(300)
  report["npc"]=p.evaluate("""()=>{const q=s=>document.querySelector(s);const b=q('#npc-talk-dialog [data-npc-next]');return {arrow:getComputedStyle(b,'::after').content,font:getComputedStyle(b).fontSize,title:getComputedStyle(q('.topbar .logo')).visibility,close:getComputedStyle(q('#npc-talk-dialog > header')).visibility,open:q('#npc-talk-dialog').open}}""")
  assert report["npc"]["arrow"]=='"▼"' and report["npc"]["font"]=="0px" and report["npc"]["title"]=="hidden" and report["npc"]["close"]=="hidden",report["npc"]
  shot(p,"guild-conversation.png")
  for _ in range(8):
   if not p.locator('#npc-talk-dialog').evaluate('e=>e.open'):break
   p.locator('#npc-talk-dialog [data-npc-next]').click()
   p.wait_for_timeout(160)
  assert not p.locator('#npc-talk-dialog').evaluate('e=>e.open')
  p.evaluate("()=>showScreen('association')")
  p.wait_for_timeout(900)
  report["association"]=p.evaluate("""()=>{const a=document.querySelector('#association').getBoundingClientRect(),s=document.querySelector('#association .town-room-scene').getBoundingClientRect(),r=document.querySelector('#association .town-room-actions');return {screen:[a.width,a.height],scene:[s.width,s.height],areaRatio:(s.width*s.height)/(a.width*a.height),rail:getComputedStyle(r).backgroundImage,board:!!document.querySelector('#association-board-object')}}""")
  assert report["association"]["areaRatio"]>.95 and report["association"]["board"],report["association"]
  shot(p,"association.png")
  report["debug_visible"]=p.locator('#public-dev-button').is_visible()
  assert report["debug_visible"]
  p.locator('#public-dev-button').click()
  p.wait_for_timeout(450)
  shot(p,"debug-confirm.png")
  # Confirm the existing save guard is used; the original save remains unchanged.
  p.get_by_role('button',name='開始する',exact=True).click()
  p.locator('#public-dev-panel[open]').wait_for()
  report["debug"]=p.evaluate("""()=>({active:window.kotamaPreviewDebugActive,saveAllowed:gameSaveEntryAllowed(),floors:[...document.querySelectorAll('#public-dev-floor option')].map(o=>o.value)})""")
  assert report["debug"]["active"] and not report["debug"]["saveAllowed"] and report["debug"]["floors"]==list("123456")
  shot(p,"debug.png")
  p.locator('#public-dev-panel [data-dev-action="close"]').click()
  # Actual narration renderer, using the real first story event and timing.
  p.evaluate("""()=>{showScreen('home');const ev=stageEvents.find(e=>e.id==='forest-intro');openEvent(ev); }""")
  p.locator('#story-event .narrator-glyph').first.wait_for(state="attached",timeout=15000)
  p.wait_for_timeout(500)
  def coords():
   return p.evaluate("""()=>Array.from(document.querySelectorAll('#story-event-text .narrator-glyph')).map(e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height,e.classList.contains('is-revealed')]})""")
  a=coords();shot(p,"narrator-partial.png");p.wait_for_timeout(550);b=coords()
  assert len(a)==len(b) and [x[:4] for x in a]==[x[:4] for x in b],(a,b)
  assert sum(x[4] for x in b)>sum(x[4] for x in a)
  report["narrator"]={"glyphs":len(a),"revealed_first":sum(x[4] for x in a),"revealed_later":sum(x[4] for x in b),"positions_unchanged":True}
  p.evaluate("()=>storyTyping.finish()")
  p.wait_for_timeout(220);c=coords()
  assert [x[:4] for x in c]==[x[:4] for x in a] and all(x[4] for x in c)
  shot(p,"narrator-complete.png")
  report["passed"]=True
 except Exception as e:
  report["passed"]=False;report["error"]=str(e);report["traceback"]=traceback.format_exc();print(report["traceback"],flush=True)
  try:shot(p,"failure.png")
  except:pass
 finally:
  (out/"results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
  browser.close()
 print(json.dumps(report,ensure_ascii=False),flush=True)
 assert report["passed"]
