"""Build the desktop city layer over the approved runtime. Only named files may change."""
from pathlib import Path
import json,hashlib,sys
here=Path(__file__).parent
base=Path(sys.argv[1])
inputs={'script.js':'ed8e582f08e3efd96c4451ebad4977423d58ac4ccdfa632846737d90192eae8e','index.html':'c9c2c5e9ae9cb197e5147684218d20de855c0e23cc5b677243f9ac46318b7a0a','facility-scene.js':'8e1937433757e6e0597559fa9052101faab64a756bd29bf9cd5771a5bb9e599c','npc-portraits.js':'dc706954718b90c0638ea36859c50773a3a39caed9430d833e262a94e03b72e6'}
inputs.update({'workshop-scene.js':'9884fafa32e62bc7559cd20d2b99a833f8461583902d8a48eb9fdf5e5e9e0c8f',
               'shop-shelf.js':'240243c1f120002b3262bf966f58afa2ae39adad86a18272ee8572c82f091327'})
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for name,h in inputs.items():assert digest(base/name)==h,name
def sub(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def between(s,a,b,block):
    start=s.index(a)
    return s[:start]+block+s[s.index(b,start):]
def read(name):return (here/name).read_text(encoding="utf-8")
npc=(base/'npc-portraits.js').read_text()
npc=sub(npc,', idleResume = null, idleOverlay = false','')
npc=npc.replace('idleResume=null;idleOverlay=false;','')
npc=between(npc,'    if(idleOverlay&&idleResume)','    if(step===','')
npc=between(npc,'  function idleLine(', '  document.addEventListener("keydown"', '''  window.KotamaNpcTalk=Object.freeze({
    openSequence:(id,pages,done)=>Array.isArray(pages)&&pages.length>0&&open(id,pages,done),
    isSequence:()=>!!sequence
  });
''')
scene=(base/'facility-scene.js').read_text()
scene=between(scene,'  function onIdle(){','  const activity=',read('idle.js'))
scene=sub(scene,'name,symbol,title,detail','name,title,detail')
scene=sub(scene,'d.querySelector(".rest-symbol").textContent=symbol;','')
scene=sub(sub(scene,'"night","☾",','"night",'),'"morning","☀",','"morning",')
scene=sub(scene,'reduced=matchMedia("(prefers-reduced-motion: reduce)").matches','reduced=reducedUiEffects()')
scene+='\n'+read('salon.js')+'\n'+read('ledger.js')+'\n'+read('ledger-refine.js')
html=(base/'index.html').read_text()
assert html.count('20261231-inn-workshop')==3
html=html.replace('20261231-inn-workshop','20270101-lumiere')
html=sub(html,'Dungeon Dawner ｜ 迷宮都市ルミエール','Dungeon Dawner <i class="city-split" aria-hidden="true"></i> 迷宮都市ルミエール')
sheet='\n'.join(read(n+'.css') for n in ['salon','ledger','lumiere','chronicle','counter','ledger-refine','prologue'])
html=sub(html,'</body>','<style id="lumiere-city">\n'+sheet+'\n</style>\n</body>')
script=(base/'script.js').read_text()
# Arrival starts on home. A modal inside the inactive title screen has no layout.
movie=next(line for line in html.splitlines() if '<dialog id="opening-movie-dialog"' in line)
assert '</dialog>' in movie
html=sub(html,movie,'')
html=sub(html,'<body data-screen="opening">','<body data-screen="opening">\n'+movie)
script=sub(script,'town-arrival.mp4","初めて街に着くシーン");','town-arrival.mp4","初めて街に着くシーン",{startup:true});')
script=between(script,'    $("home-chapter-progress").textContent =','  }\n  const box=$("home-party")',read('route.js'))
script=between(script,'function animateTownTravel(el,from,to){','// Navigation-only location caption',read('travel.js'))
script=sub(script,'window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches?90:380','reducedUiEffects()?0:265')
from voices import apply_voices, apply_shop_fallback
from inn import inject
npc,scene,script,html=apply_voices(npc,scene,script,html)
npc,scene,script,html=inject(npc,scene,script,html,json.loads(read("choices.json")),read("view-scene.js")+read("chronicle.js"))
# Keep the rotating short greeting. Only a deliberate Talk click opens Serina's scene.
scene=sub(scene,'  const greetings={guild:"serina",inn:"noel"};','')
scene=sub(scene,'    if(s!=="inn"&&greetings[s])document.querySelector(`#${s} [data-npc-talk="${greetings[s]}"]`)?.click();','')
scene=sub(scene,'(greetings[s]&&!(previous==="formation"&&s==="guild"))||(s==="training"&&workshop())','s==="inn"||workshop()')
npc=sub(npc,'page=sequence?.[step]', 'page=(sequence||thread)?.[step]')
npc=sub(npc,'d.querySelector(".npc-talk-name").textContent=actor.name;', '''d.dataset.chime=String(!!page?.owl||!!page?.text?.match(/チリリッ|キリ、チリン|チリ、って/));
    currentName=page?.owl?"トキ":actor.name;
    d.querySelector(".npc-talk-name").textContent=currentName;''')
npc=sub(npc,'textContent=actor.facility;', 'textContent=page?.owl?"マギ人形":actor.facility;')
npc=sub(npc,'if(!sequence&&step===0', 'if(!sequence&&!thread&&step===0')
npc=sub(npc,'const lineEl=d.querySelector', 'currentLine=line;\n    const lineEl=d.querySelector')
npc=sub(npc,'sequence?.length??actor.lines.length','sequence?.length??thread?.length??actor.lines.length')
npc=sub(npc,'setFacility(active,face.expression);','offer(page,typing);\n    setFacility(active,face.expression);')
npc=sub(npc,'active=face.id;step=0;', 'resetConversation();\n    active=face.id;thread=pages?null:nextStory(active);step=0;')
npc=sub(npc,'if(step===(sequence?.length??actors[active].lines.length)-1){','if(pendingChoices)return;\n    if(step===(sequence?.length??thread?.length??actors[active].lines.length)-1){')
npc=sub(npc,'}else{step++;paint();}', '}else{remember();step++;paint();}')
npc=sub(npc,'active=null;step=0;sequence=null;', 'resetConversation();active=null;step=0;sequence=null;')
# A native close event can arrive after Escape and an immediate reopen.
npc=sub(npc,'if(d.open&&sequence)return false;', 'if((d.open&&sequence)||pendingCompletion)return false;')
npc=sub(npc,'dialog()?.addEventListener("close",()=>{','dialog()?.addEventListener("close",()=>{\n      if(dialog()?.open)return;')
owl='<span class="magi-owl" role="img" aria-label="鍵を預かるマギ人形、トキ"><i></i><b></b></span>'
html=sub(html,'<figure class="facility-npc-art"><img src="./assets/characters/noel-scene/',owl+'<figure class="facility-npc-art"><img src="./assets/characters/noel-scene/')
html=sub(html,'<div class="npc-talk-body">',owl+'<ol class="talk-history" aria-label="この会話の履歴"></ol><section aria-label="コタマの返答" class="reply-tray"></section><div class="npc-talk-body">')
html=sub(html,'type="button" data-npc-next aria-label="次へ"','type="button" autofocus data-npc-next aria-label="次へ"')
npc=sub(npc,'page?.mood||expressions[step]||"normal"','page?.mood||(active==="serina"&&step===2?"normal":expressions[step])||"normal"')
npc=sub(npc,'d.dataset.actor=active;','''if(active==="miruka"&&Number.isInteger(page?.pose)&&page.pose>=0&&page.pose<=5){
      face.portrait="./assets/characters/miruka-scene-v2/miruka-P"+page.pose+".webp";
    }
    d.dataset.actor=active;''')
eye='<button type="button" class="scene-hide" aria-keyshortcuts="H" aria-label="会話表示を隠す" title="会話表示を隠す（H）　クリックで元に戻す"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12Q12 -2 22 12Q12 26 2 12Z"/><circle cx="12" cy="12" r="3.5"/></svg><kbd>H</kbd></button>'
html=sub(html,'<div class="npc-talk-controls">','<div class="npc-talk-controls">'+eye)
html=sub(html,'<ol class="talk-history"','<button class="scene-return" type="button" aria-label="会話表示を戻す" hidden></button><ol class="talk-history"')
html=sub(html,'shop-shelf.js?v=20261222-miruka-v2','shop-shelf.js?v=20270101-lumiere')
html=sub(html,'workshop-scene.js?v=20261222-workshop-gear-only','workshop-scene.js?v=20270101-lumiere')
shelf=apply_shop_fallback((base/'shop-shelf.js').read_text())
shelf=sub(shelf,'function shopConfirm(message, trigger, action = "確定")','function shopConfirm(message, trigger, action = "確定", cost = 0, key)')
shelf=sub(shelf,'return kotamaAskChoice({title:action+"の確認",message,accept:action+"する",danger:true});',
  'return confirmAtCounter({title:action+"の確認",message,accept:action+"する",danger:true}, {place:"buy",difference:-cost,key,words:"ミルカ「お主、これでよいな？」"});')
shelf=sub(shelf,'trigger, "購入") &&','trigger, "購入", cost, key) &&')
script=sub(script,'const message=x.name+" ×"+n+" を "+total+" Gで売却しますか？";if(!await kotamaAskChoice({title:"売却の確認",message,accept:"売却する",danger:true}))return;',
  '''const message=x.name+" ×"+n+"　／　"+total.toLocaleString("ja-JP")+" G";
 const repay=KotamaReleaseScope.limited?Math.min(economyLedger.tab,total):0;
 if(!await confirmAtCounter({title:"売却の確認",message,accept:"売却する",danger:true},
    {place:"sell",key:x.id,difference:total-repay,account:repay?"組合への返済　−"+repay+" G":"",
      words:total?"ミルカ「この値で買い取るが、よいかの？」":"ミルカ「この品は引き取りだけじゃ。銭は出せぬぞ？」"}))return;''')
script=sub(script,'kotamaAskChoice({title:"宿泊の確認",message:stayMessage,accept:"宿泊する",danger:true})',
   'confirmAtCounter({title:"宿泊の確認",message:stayMessage,accept:"宿泊する",danger:true}, {place:"inn",difference:q.tab-q.price,words:!economyLedger.firstStayed?"ノエル「今夜は、うちのおごり……。ほら、鍵だよ」":"ノエル「トキ、いつものお部屋……お願いねぇ」"})')
script+='\n'+read('counter.js')
work=(base/'workshop-scene.js').read_text()
# The first-visit tutorial is owned by facility-scene. Never synthesize a talk click on entry.
work='/* The forge opens on request. Skill progression retains its own routes. */\n'+work[work.index('(() => {'):work.index('  let wasTraining')]+'})();\n'
work=between(work,'    document.querySelectorAll(', '    const tab =', '')
# Do not let a second action on the outgoing screen open a dialogue over the
# destination. The next scene and its own greetings run after input is restored.
script=sub(script,'  townTravelPending=true;curtain.textContent=TOWN_LOCATION_NAMES[name];curtain.hidden=false;', '''  townTravelPending=true;curtain.textContent=TOWN_LOCATION_NAMES[name];curtain.hidden=false;
  const lock=new AbortController();
  const swallow=e=>{
    if(e.type==="keydown"&&(e.altKey||e.ctrlKey||e.metaKey))return;
    e.preventDefault();
    e.stopImmediatePropagation();
  };
  for(const type of ["keydown","pointerdown","click"]){
    window.addEventListener(type,swallow,{capture:true,signal:lock.signal});
  }''')
script=sub(script,'finally{curtain.hidden=true;townTravelPending=false;}','finally{lock.abort();curtain.hidden=true;townTravelPending=false;}')
scene=sub(scene,'  const busy=()=>document.hidden||','''  const menuOpen=()=>document.querySelector("#list-menu:not([hidden]),#save-dialog:not([hidden]),#load-dialog:not([hidden])");
  const busy=()=>townTravelPending||menuOpen()||document.hidden||''')
scene=sub(scene,'  function greet(s){\n    greetTimer=0;', '''  let deferredGreeting=null;
  const resumeGreeting=new MutationObserver(()=>{
    if(!deferredGreeting||menuOpen())return;
    const s=deferredGreeting;
    deferredGreeting=null;
    if(s===screen()&&!townTravelPending)greetTimer=setTimeout(()=>greet(s),180);
  });
  for(const el of document.querySelectorAll("#list-menu,#save-dialog,#load-dialog")){
    resumeGreeting.observe(el,{attributes:true,attributeFilter:["hidden"]});
  }
  function greet(s){
    greetTimer=0;
    if(s===screen()&&!townTravelPending&&menuOpen()){deferredGreeting=s;return;}''')
scene=sub(scene,'    clearTimeout(greetTimer);','    clearTimeout(greetTimer);deferredGreeting=null;')
for resource in ['script.js','facility-scene.js']:
    html=sub(html,resource+'?v=20270101-lumiere"',resource+'?v=20270101-lumiere2"')
# The journal is a child of Home. It must not stay expanded in a hidden
# parent or the next explicit request will accidentally close the journal.
script=sub(script,'  const battleBackdrop=$("battle");','''  if(previousScreen==="home"&&name!=="home"){
    $("event-gallery").hidden=true;
    $("event-gallery-button")?.setAttribute("aria-expanded","false");
  }
  const battleBackdrop=$("battle");''')
# Inline styles resolve a CSS variable's URL relative to index.html on Pages.
assert html.count('var(--shop-bg-image)') == 2
html=html.replace('var(--shop-bg-image)','url("./assets/ui/shop-steampunk-20261224.webp")')
for name,s in [('shop-shelf.js',shelf),('workshop-scene.js',work),('script.js',script),('facility-scene.js',scene),('npc-portraits.js',npc),('index.html',html)]:
    (base/name).write_text(s,encoding="utf-8")
image='assets/ui/inn-celestial.webp'
assert not (base/image).exists()
(base/image).write_bytes((here/'inn-celestial.webp').read_bytes())
owl="assets/ui/magi-owl.webp"
assert not (base/owl).exists()
(base/owl).write_bytes((here/'magi-owl.webp').read_bytes())
print(json.dumps(dict(before=inputs,after={p:digest(base/p) for p in [*inputs,image,owl]})))
