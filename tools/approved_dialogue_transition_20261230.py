import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]); public='--public' in sys.argv
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
paths=['index.html','script.js','facility-scene.js']
before={n:sha(root/n) for n in paths}
if public:
 assert before=={'index.html':'df0ee320377c990b747d88893234463f9e2e0ecf07eef2e7d2724fb7f8f94474','script.js':'e80e8e2f11258bd469067a50b0269d3f83ad948dc84593bac75279802048ca31','facility-scene.js':'b1663d7412d0060d071ec15f2d8429533502948d8ebf8e15eb5defff05b9c619'},before
def replace(s,a,b):
 assert s.count(a)==1,(a[:90],s.count(a))
 return s.replace(a,b,1)
s=(root/'script.js').read_text()
s=replace(s,'function typeDialogueText(el,text,options={}){','''// Narration keeps its complete layout from the first frame. Reveal glyphs
// without replacing text nodes, including at final completion or after a line break.
function typeNarratorText(el,text){
  const source=String(text??"");
  const glyphs=[], fragment=document.createDocumentFragment();
  for(const line of source.split("\\n")){
    const row=document.createElement("span");row.className="narrator-line";
    for(const ch of Array.from(line)){
      const glyph=document.createElement("span");glyph.className="narrator-glyph";
      glyph.textContent=ch;glyph.setAttribute("aria-hidden","true");row.append(glyph);
      glyphs.push({glyph,ch,lineEnd:false});
    }
    if(glyphs.length)glyphs[glyphs.length-1].lineEnd=true;
    fragment.append(row);
  }
  el.replaceChildren(fragment);el.setAttribute("aria-label",source);
  let shown=0,raf=0,typing=true,resolveDone;
  const done=new Promise(resolve=>{resolveDone=resolve;});
  const speed=dialogueSpeedMs(),base=speed===0?0:Math.max(100,Math.round(150*Math.sqrt(speed/55)));
  const reveal=entry=>entry.glyph.classList.add("is-revealed");
  const finish=()=>{if(!typing)return;typing=false;cancelAnimationFrame(raf);glyphs.forEach(reveal);resolveDone();};
  const cancel=()=>{typing=false;cancelAnimationFrame(raf);resolveDone();};
  if(!base||!glyphs.length)finish();
  else{
    let nextAt=performance.now()+base;
    const tick=now=>{
      if(!typing)return;
      if(now>=nextAt){
        const entry=glyphs[shown++];reveal(entry);
        if(shown===glyphs.length){finish();return;}
        nextAt=now+Math.max(entry.lineEnd?base*4:base,dialogueCharPause(entry.ch,base));
      }
      raf=requestAnimationFrame(tick);
    };
    raf=requestAnimationFrame(tick);
  }
  return Object.freeze({done,finish,cancel,isTyping:()=>typing});
}
function typeDialogueText(el,text,options={}){
  if(options.narrator)return typeNarratorText(el,text);''')
s=replace(s,'  modal?.classList.remove("story-visible");\n  await storySleep(storySkip?0:700);','''  if(state.screen==="field"&&document.body.hasAttribute("data-first-field-cover")&&modal?.hasAttribute("data-floor-entry-story"))document.body.setAttribute("data-narrator-map-bridge","");
  modal?.classList.remove("story-visible");
  await storySleep(storySkip?0:700);''')
s=replace(s,'showScreen(townFormationReturn);story6fOpenOnceDialogue("story-6f-party-confirm");','''showScreen(townFormationReturn); // Ordinary recruitment/formation must not trigger the first-arrival dialogue.'''.rstrip()+ '\n')
# A limited public diagnostic mode uses the established in-memory-only save guard.
# Private development admin tools are unchanged, and are never included in public output.
s+='''

// Public-scope development session: explicitly started, never saved, only published floors.
// The original development admin panel is untouched in unlimited builds.
document.addEventListener("DOMContentLoaded",()=>{
  if(!KotamaReleaseScope.limited||typeof initAdminTools==="function"||document.getElementById("public-dev-button"))return;
  const button=document.createElement("button");button.id="public-dev-button";button.type="button";button.textContent="デバッグモード";
  const panel=document.createElement("dialog");panel.id="public-dev-panel";panel.setAttribute("aria-label","デバッグモード");
  panel.innerHTML='<h2>デバッグモード</h2><p>公開範囲（1〜6F）の動作確認専用。変更はセーブされません。</p><label>移動先 <select id="public-dev-floor"><option value="1">1F</option><option value="2">2F</option><option value="3">3F</option><option value="4">4F</option><option value="5">5F</option><option value="6">6F</option></select></label><div class="public-dev-actions"><button type="button" data-dev-action="move">移動</button><button type="button" data-dev-action="heal">全回復</button><button type="button" data-dev-action="close">閉じる</button><button type="button" data-dev-action="exit">終了して再読み込み</button></div>';
  document.body.append(button,panel);
  const available=()=>!townIntroPhase()&&!activeEvent&&!document.body.hasAttribute("data-first-field-cover")&&!document.body.hasAttribute("data-narrator-map-bridge")&&["home","town","guild","association","inn","shop","formation","training","field"].includes(state.screen);
  const update=()=>{button.hidden=!available();button.textContent=window.kotamaPreviewDebugActive?"DEV · 保存なし":"デバッグモード";};
  const observer=new MutationObserver(update);
  observer.observe(document.body,{attributes:true,attributeFilter:["data-screen","data-town-intro","data-first-field-cover","data-narrator-map-bridge"]});
  window.kotamaPreviewDebugUpdate=update;
  button.addEventListener("click",async()=>{
    if(!available())return;
    if(!window.kotamaPreviewDebugActive){
      if(!await kotamaAskChoice({title:"デバッグ開始",message:"一時的な検証モードに入ります。以降の進行は保存されません。終了時は最後の通常セーブに戻ります。",accept:"開始する"}))return;
      if(!available())return;
      window.kotamaPreviewDebugActive=true;updateListMenuForScreen();update();
    }
    if(!panel.open)panel.showModal();
  });
  panel.addEventListener("click",async e=>{
    const action=e.target.closest("[data-dev-action]")?.dataset.devAction;
    if(!action||!window.kotamaPreviewDebugActive)return;
    if(action==="close"){panel.close();return;}
    if(action==="exit"){panel.close();location.reload();return;}
    if(!available())return;
    if(action==="heal"){fieldFullHeal();renderAll();return;}
    if(action==="move"){
      const floor=Number(document.getElementById("public-dev-floor").value);
      if(!Number.isInteger(floor)||floor<1||floor>6)return;
      const n=Math.ceil(floor/3),f=(floor-1)%3;
      if(!KotamaReleaseScope.allowedArea(n))return;
      panel.close();fieldFirstIntroSet(false);fieldState.lock=false;
      await fieldEnterArea(n,{floor:f,fromHome:true,adminSkip:true});
    }
  });
  update();
});
'''
(root/'script.js').write_text(s)
h=(root/'index.html').read_text()
h=replace(h,'<body data-screen="opening">','<body data-screen="opening">\n  <div id="narrator-map-bridge" aria-hidden="true"></div>')
h=replace(h,"function hide(){stopTips();stopWatch();visibleWait=0;",'''function hide(){if(document.body.dataset.screen!=='field')document.body.removeAttribute('data-narrator-map-bridge');stopTips();stopWatch();visibleWait=0;''')
h=replace(h,"if(document.body.dataset.screen==='field')hide();}};","if(document.body.dataset.screen==='field'){hide();document.body.removeAttribute('data-narrator-map-bridge');}}};")
h=replace(h,'script.js?v=20261230-entrance-narrator','script.js?v=20261230-dialogue-transition')
h=replace(h,'<button id="town-intro-next" type="button" class="secondary-button" hidden>次へ</button>','<button id="town-intro-next" type="button" class="secondary-button" aria-label="次へ" hidden>▼</button>')
h=replace(h,'<style id="entrance-narrator-refinement">','''<style id="dialogue-transition-refinement">
/* All lines occupy their final width before a single glyph becomes visible. */
#story-event .story-event-text .narrator-line{display:block!important;white-space:pre-wrap!important;text-align:center!important;min-height:1.4em;}
#story-event .story-event-text .narrator-glyph{display:inline!important;visibility:hidden!important;opacity:0!important;animation:none!important;transform:none!important;filter:none!important}
#story-event .story-event-text .narrator-glyph.is-revealed{visibility:visible!important;opacity:1!important}
/* The story stays black through the actual first-render handoff; genuine slow/failing
   loads still retain their original recovery path and controls. */
#narrator-map-bridge{display:none;position:fixed;inset:0;background:#000;z-index:2147483646;pointer-events:none}
body[data-narrator-map-bridge] #narrator-map-bridge{display:block}
body[data-narrator-map-bridge] #kotama-3d-loading[data-load-state="loading"] :is(.loading-inner,#kotama-loading-tip){visibility:hidden!important}
/* The same discreet gold triangle as the labyrinth conversations. Keep the
   underlying text for the existing accessible next/end action. */
body:has(#npc-talk-dialog[open]) .game>.topbar .logo{visibility:hidden!important}
body:has(#npc-talk-dialog[open]) .game>.topbar{background:transparent!important;border:0!important;box-shadow:none!important}
#npc-talk-dialog[open] > header{visibility:hidden!important;pointer-events:none!important}
body:has(#npc-talk-dialog[open]) #npc-talk-dialog[open] [data-npc-next],
#story-event[data-town-intro-dialogue] #town-intro-next:not([hidden]){
  background:none!important;border:0!important;border-radius:0!important;box-shadow:none!important;
  color:#e6d5ac!important;text-shadow:0 1px 5px #031019!important;
  min-width:44px!important;height:44px!important;min-height:44px!important;padding:0!important;
  opacity:.9!important;animation:none!important;transform:none!important;line-height:1!important;cursor:pointer
}
body:has(#npc-talk-dialog[open]) #npc-talk-dialog[open] [data-npc-next]{font-size:0!important}
body:has(#npc-talk-dialog[open]) #npc-talk-dialog[open] [data-npc-next]::after{content:"▼";font-size:clamp(16px,1.5vw,25px);letter-spacing:0}
body:has(#npc-talk-dialog[open]) #npc-talk-dialog[open] [data-npc-next]:is(:hover,:focus-visible),
#story-event[data-town-intro-dialogue] #town-intro-next:is(:hover,:focus-visible){color:#fff5d3!important;filter:drop-shadow(0 0 5px #efcc8a);outline:none!important}
/* Association: place the existing room art behind the whole interactive screen,
   use the same slim gradient rail and warm light as the other destinations. */
body.town-shell[data-screen="association"]:not([data-town-intro]) main>#association.active {
  position:relative!important;isolation:isolate!important;display:block!important;overflow:hidden!important;
  padding:0!important;gap:0!important;background:transparent!important;border:0!important;
  min-height:0!important;height:100%!important;width:100%!important
}
body[data-screen="association"]:not([data-town-intro]) #association .town-room-layout{
  position:absolute!important;inset:0!important;display:block!important;min-height:0!important;
  height:100%!important;width:100%!important;padding:0!important;gap:0!important;background:none!important
}
body[data-screen="association"]:not([data-town-intro]) #association .town-room-scene{
  position:absolute!important;inset:0!important;z-index:0!important;width:100%!important;height:100%!important;
  min-height:0!important;max-height:none!important;max-width:none!important;background-size:cover!important;
  background-position:center!important;border:0!important;border-radius:0!important;box-shadow:none!important
}
body[data-screen="association"]:not([data-town-intro]) #association .town-room-scene::before{
  content:"";position:absolute;inset:0;z-index:0;pointer-events:none;
  background:linear-gradient(90deg,#060f19ee 0%,#06131dcc 14%,#07131d82 27%,transparent 49%),
    linear-gradient(0deg,#06131d8a,transparent 25%,transparent 82%,#06131d73)
}
body[data-screen="association"]:not([data-town-intro]) #association .town-room-heading{
  position:absolute!important;z-index:3!important;top:clamp(6px,2vh,22px)!important;left:clamp(10px,2.5vw,38px)!important;
  right:auto!important;display:flex!important;flex-wrap:wrap;align-items:center;gap:8px 16px!important;
  max-width:94%;padding:0!important;background:none!important;border:0!important
}
body[data-screen="association"]:not([data-town-intro]) #association .town-room-heading h2{
  font:700 clamp(17px,2.1vw,32px)/1.3 var(--fac-type,serif)!important;letter-spacing:.06em;color:#f5e5bc!important
}
body[data-screen="association"]:not([data-town-intro]) #association .town-room-heading button{
  color:#dbc293!important;background:none!important;border:0!important;box-shadow:none!important;
  min-width:0!important;padding:5px 8px!important;text-shadow:0 1px 5px #000;font-size:clamp(12px,1.2vw,16px)!important
}
body[data-screen="association"]:not([data-town-intro]) #association .town-room-actions{
  position:absolute!important;z-index:2!important;top:clamp(54px,12dvh,110px)!important;left:clamp(10px,2.5vw,38px)!important;
  bottom:clamp(7px,2vh,24px)!important;width:clamp(180px,24vw,390px)!important;max-width:45%!important;
  height:auto!important;display:flex!important;flex-direction:column!important;overflow-y:auto!important;
  background:none!important;border:0!important;box-shadow:none!important;padding:0!important
}
body[data-screen="association"]:not([data-town-intro]) #association .town-room-actions>button:not([hidden]){
  background:linear-gradient(90deg,#c7a16d80,transparent 95%) 0 100%/100% 1px no-repeat!important;
  color:#f4e7cb!important;min-height:clamp(34px,6.1dvh,60px)!important
}
body[data-screen="association"]:not([data-town-intro]) #association .town-room-actions>button:not([hidden]):is(:hover,:focus-visible,:active){
  background:linear-gradient(90deg,#c7a16d80,transparent 95%) 0 100%/100% 1px no-repeat,linear-gradient(90deg,#ba874b65,transparent 90%)!important;
  text-shadow:0 0 9px #efc589!important
}
body[data-screen="association"]:not([data-town-intro]) #association #association-board-object{
  z-index:1!important;left:43%!important;top:31%!important;width:clamp(110px,13vw,208px)!important;
  height:auto!important;min-height:44px!important;padding:8px!important;transform:none!important;
  background:linear-gradient(90deg,#07121bd1,#07121b60)!important;border:1px solid #c9a76c70!important;
  box-shadow:0 3px 14px #06111b66!important
}
body[data-screen="association"]:not([data-town-intro]) #association .association-elder{
  z-index:1!important;right:3%!important;bottom:4%!important;
}
body[data-screen="association"]:not([data-town-intro]) #association .association-elder span{
  background:#07121b85!important;border:0!important;color:#f4e4c3!important
}
@media(max-height:500px) and (orientation:landscape){
  body[data-screen="association"]:not([data-town-intro]) #association .town-room-heading{top:5px!important}
  body[data-screen="association"]:not([data-town-intro]) #association .town-room-actions{top:46px!important;width:32vw!important}
  body[data-screen="association"]:not([data-town-intro]) #association #association-board-object{left:48%!important}
}
#public-dev-button{position:fixed;z-index:1100;bottom:max(7px,env(safe-area-inset-bottom));left:max(10px,env(safe-area-inset-left));font-size:12px!important;line-height:1.2!important;min-height:28px;padding:5px 10px!important;background:#13232be8!important;color:#f1d19a!important;border:1px solid #c9a46e99!important;border-radius:2px!important;cursor:pointer}
#public-dev-button[hidden]{display:none!important}
#public-dev-panel{width:min(460px,90vw);padding:22px;background:#0a1c29;color:#f5e7c9;border:1px solid #bda06c;border-radius:4px}
#public-dev-panel::backdrop{background:#0009}
#public-dev-panel .public-dev-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
#public-dev-panel :is(button,select){min-height:40px;padding:7px 12px}
</style>
<style id="entrance-narrator-refinement">''')
h=replace(h,'facility-scene.js?v=20261222-guild-association-split','facility-scene.js?v=20261230-formation-return')
(root/'index.html').write_text(h)
f=(root/'facility-scene.js').read_text()
f=replace(f,'  new MutationObserver(() => {\n    const screen = document.body.dataset.screen;\n    if (screen !== previous && greetings[screen]) {\n      // Let the town-travel curtain/enter animation finish first.\n      clearTimeout(greetTimer);\n      greetTimer = setTimeout(() => greet(screen), 450);\n    }\n    if (!greetings[screen]) clearTimeout(greetTimer);\n    previous = screen;\n  }).observe(document.body, { attributes: true, attributeFilter: ["data-screen"] });','  new MutationObserver(() => {\n    const screen = document.body.dataset.screen;\n    if (screen === previous) return;\n    clearTimeout(greetTimer);\n    const returningFromFormation = previous === "formation" && screen === "guild";\n    if (greetings[screen] && !returningFromFormation) {\n      // Let the town-travel curtain/enter animation finish first.\n      greetTimer = setTimeout(() => greet(screen), 450);\n    }\n    previous = screen;\n  }).observe(document.body, { attributes: true, attributeFilter: ["data-screen"] });')
f=replace(f,"   The left menu's 会話する replays it any time. Lines and expressions","   Returning from recruitment/formation is not a new facility visit.\n   The left menu's 会話する replays it any time. Lines and expressions")
(root/'facility-scene.js').write_text(f)
print(json.dumps({'before':before,'after':{n:sha(root/n) for n in paths},'sizes':{n:(root/n).stat().st_size for n in paths}},ensure_ascii=False))
