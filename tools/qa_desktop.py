from pathlib import Path
from playwright.sync_api import sync_playwright
import json
out = Path("atelier-qa")
out.mkdir(exist_ok=True)
with sync_playwright() as p:
 b = p.chromium.launch(args=["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"])
 page=b.new_page(viewport={"width":1918,"height":936},locale="ja-JP")
 page.set_default_timeout(5000)
 errors=[]
 page.on("pageerror", lambda e:errors.append(str(e)))
 def snap(n):
  page.wait_for_timeout(650)
  page.screenshot(path=str(out/(n+'.jpg')),quality=91)
 page.goto("http://127.0.0.1:8765/?skipOpening=1",wait_until="domcontentloaded")
 page.wait_for_function("()=>typeof showScreen==='function' && document.body.dataset.screen==='home'",timeout=30000)
 page.evaluate("""()=>{
 fieldState.flags[TOWN_INTRO.complete]=true;
 state.firstStageStarted=true;state.party=['kotama','warrior','knight','mage','healer'];
 inventory.potion=3;materials.slime_jelly=2;
 $('bgm-toggle').checked=$('se-toggle').checked=false;
 showScreen('home');
 }""")
 snap("home")
 page.locator('#start-button').hover()
 snap('home-hover')
 page.mouse.move(2,2)
 page.evaluate("""()=>{
   fieldState.flags['floor:1-0']=true;
   fieldState.flags['floor:1-1']=true;
   showScreen('home');
 }""")
 assert page.locator('#home .city-trail i.visited').count()==2
 snap("home-progress")
 page.evaluate("""()=>{delete fieldState.flags['floor:1-0'];delete fieldState.flags['floor:1-1']}""")
 page.evaluate("showScreen('opening')")
 snap("title")
 result={}
 for w,h in [(1918,936),(2560,1080),(1280,800)]:
  page.set_viewport_size({"width":w,"height":h})
  for s in ['training','inn','shop','guild','association','town']:
   page.evaluate("""s=>{showScreen(s);document.querySelector('#'+s+' [data-npc-talk]')?.click()}""",s)
   page.locator('#npc-talk-dialog[open]').wait_for()
   page.wait_for_timeout(600)
   key=f'{s}-{w}'
   result[key]=page.evaluate("""s=>{
    const scene=document.querySelector('#'+s+(s==='association'?' .town-room-scene':s==='town'?' .town-street-backdrop':''));
    const layers=[getComputedStyle(scene),getComputedStyle(scene,'::before'),getComputedStyle(scene,'::after'),getComputedStyle(document.querySelector('#npc-talk-dialog'))];
    return layers.filter(style=>style.backgroundImage.includes('url(')).map(st=>[st.backgroundImage.slice(-85),st.backgroundSize,st.backgroundRepeat,st.backgroundPosition,st.width,st.height])
   }""",s)
   if w==1918 or (s in ['training','inn'] and w>2000):snap("talk-"+key)
   page.evaluate("document.querySelector('#npc-talk-dialog').close()")
   page.wait_for_timeout(140)
 print(result,flush=True)
 (out/'frames.json').write_text(json.dumps({'errors':errors,'layers':result},indent=2,ensure_ascii=False))
 b.close()
 assert not errors,errors
 for key,layers in result.items():
  assert layers and all(all(v.strip()=="no-repeat" for v in r[2].split(',')) and "cover" in r[1] for r in layers), (key,layers)
