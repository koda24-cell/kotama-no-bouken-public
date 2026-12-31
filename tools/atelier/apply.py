"""Build the desktop city layer over the approved runtime. Only named files may change."""
from pathlib import Path
import json,hashlib,sys
here=Path(__file__).parent
base=Path(sys.argv[1])
inputs={'script.js':'ed8e582f08e3efd96c4451ebad4977423d58ac4ccdfa632846737d90192eae8e','index.html':'c9c2c5e9ae9cb197e5147684218d20de855c0e23cc5b677243f9ac46318b7a0a','facility-scene.js':'8e1937433757e6e0597559fa9052101faab64a756bd29bf9cd5771a5bb9e599c','npc-portraits.js':'dc706954718b90c0638ea36859c50773a3a39caed9430d833e262a94e03b72e6'}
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
scene+='\n'+read('salon.js')+'\n'+read('ledger.js')
html=(base/'index.html').read_text()
assert html.count('20261231-inn-workshop')==3
html=html.replace('20261231-inn-workshop','20270101-lumiere')
html=sub(html,'Dungeon Dawner ｜ 迷宮都市ルミエール','Dungeon Dawner <i class="city-split" aria-hidden="true"></i> 迷宮都市ルミエール')
sheet='\n'.join(read(n+'.css') for n in ['salon','ledger','lumiere'])
html=sub(html,'</body>','<style id="lumiere-city">\n'+sheet+'\n</style>\n</body>')
script=(base/'script.js').read_text()
script=between(script,'    $("home-chapter-progress").textContent =','  }\n  const box=$("home-party")',read('route.js'))
script=between(script,'function animateTownTravel(el,from,to){','// Navigation-only location caption',read('travel.js'))
script=sub(script,'window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches?90:380','reducedUiEffects()?0:265')
for name,s in [('script.js',script),('facility-scene.js',scene),('npc-portraits.js',npc),('index.html',html)]:
    (base/name).write_text(s,encoding="utf-8")
image='assets/ui/inn-celestial.webp'
assert not (base/image).exists()
(base/image).write_bytes((here/'inn-celestial.webp').read_bytes())
print(json.dumps(dict(before=inputs,after={p:digest(base/p) for p in [*inputs,image]})))
