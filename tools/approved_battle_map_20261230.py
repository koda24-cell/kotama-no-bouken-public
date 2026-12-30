from pathlib import Path
import hashlib,sys,re
root=Path(sys.argv[1])
def replace(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a))
 return s.replace(a,b)
def write(p,s):
 p.write_bytes(s.encode());print(p.name,len(s.encode()),hashlib.sha256(s.encode()).hexdigest())
p=root/'field/field-3d-view.js';s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=="d52ccb4a51ad6c12ca37ab796333ccef39bc938bafe7e15e96a706f4fd2b56e7"
# Render an isolated, non-persistent backdrop using the already-loaded scene.
# Do not change graphics settings, field coordinates or combat state.
marker='// 試験表示の切り替え（管理パネルから）。localStorage だけを書き、セーブデータには触れない'
s=replace(s,marker,'''// Freeze the current actual map at battle entry. Hide the field enemy sprites
// during this extra render so the live combat opponent is not duplicated.
function captureBattleBackdrop(){
  if(!active()||!g.canvas||!g.camera||!g.renderer||g.renderer.getContext().isContextLost())return null;
  const hidden=[...g.foes.values()].map(v=>[v.grp,v.grp.visible]);
  if(g.near)hidden.push([g.near,g.near.visible]);
  hidden.forEach(([obj])=>{obj.visible=false;});
  try{
    if(g.animeTrial)g.animeTrial.render(g.scene,g.camera,fieldState.area);
    else if(g.composer)g.composer.render();
    else g.renderer.render(g.scene,g.camera);
    const w=g.canvas.width,h=g.canvas.height;if(w<32||h<32)return null;
    const copy=document.createElement('canvas');
    const ratio=Math.min(1,1280/w,800/h);
    copy.width=Math.max(1,Math.round(w*ratio));copy.height=Math.max(1,Math.round(h*ratio));
    const ctx=copy.getContext('2d');if(!ctx)return null;
    ctx.drawImage(g.canvas,0,0,copy.width,copy.height);
    // A lost/blank drawing buffer must never replace the approved fallback art.
    const test=document.createElement('canvas');test.width=24;test.height=16;
    const sample=test.getContext('2d',{willReadFrequently:true});sample.drawImage(copy,0,0,24,16);
    const data=sample.getImageData(0,0,24,16).data;
    let lit=0;for(let i=0;i<data.length;i+=4)if(data[i+3]>0&&Math.max(data[i],data[i+1],data[i+2])>20)lit++;
    if(lit<24)return null;
    return copy.toDataURL('image/jpeg',.83);
  }catch(error){console.warn('[field-3d] battle backdrop fallback',error);return null;}
  finally{hidden.forEach(([obj,visible])=>{obj.visible=visible;});}
}

'''+marker)
s=replace(s,'window.KotamaField3D = { active, input, build, frame, toggle,','window.KotamaField3D = { active, input, build, frame, captureBattleBackdrop, toggle,')
write(p,s)

p=root/'battle-ui-preview.js';s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=="11c19d413c7cf0a8ab194e099b5a26c237a818748c0ac5c0b0663c5cd41aa8bc"
s=replace(s,'''    const railSync = new MutationObserver(() => { primaryRail.hidden = !battle.classList.contains("battle-preview-side-open"); });
    if (commands) railSync.observe(commands, {childList:true});''','''    // The same layout update owns both panels; no competing delayed observer.''')
s=replace(s,'    let commandSyncPending = false;\n','')
s=replace(s,'      const main = battleState.menuMode === "main";','      const main = battleState.menuMode === "main" || battleState.busy || !currentActor();')
s=replace(s,'''      if (commandSyncPending) return;
      commandSyncPending = true;
      requestAnimationFrame(() => { commandSyncPending = false; updateCommandLayout(); if(typeof tutorialRefreshBattleGuide==="function") tutorialRefreshBattleGuide(); });''','''      // Mutation observers run before the next paint. Do not defer until an
      // animation frame: old submenu geometry would paint a duplicate rail.
      updateCommandLayout();
      if(typeof tutorialRefreshBattleGuide==="function") tutorialRefreshBattleGuide();''')
write(p,s)

p=root/'script.js';s=p.read_text()
s=replace(s,'const previousScreen=state.screen;if(name!=="association"','''const previousScreen=state.screen;
  const battleBackdrop=$("battle");
  if(name==="battle"&&previousScreen==="field"){
    const art=window.KotamaField3D?.captureBattleBackdrop?.();
    if(art){battleBackdrop?.style.setProperty("--battle-live-art",'url("'+art+'")');battleBackdrop?.setAttribute("data-backdrop","live-map");}
    else{battleBackdrop?.style.removeProperty("--battle-live-art");battleBackdrop?.setAttribute("data-backdrop","floor-art");}
  }else if(name!=="battle"||previousScreen!=="battle"){
    battleBackdrop?.style.removeProperty("--battle-live-art");battleBackdrop?.removeAttribute("data-backdrop");
  }
  if(name!=="association"''')
s=replace(s,'${skillIconMarkup(actor.id,s)}${esc(s.name)} <small>${s.treeLevel?','${skillIconMarkup(actor.id,s)}<span class="skill-command-name">${esc(s.name)}</span><small>${s.treeLevel?')
write(p,s)
p=root/'index.html';s=p.read_text()
for file in ['battle-ui-preview.js','field/field-3d-view.js']:
 pattern=r'(src="\./'+re.escape(file)+r'\?v=)[^"]+'
 s,n=re.subn(pattern,r'\g<1>20261230-battle-map',s);assert n==1
css="""
<style id="battle-map-command-refinement">
/* The prior floor-01 WEBP was absent. Always choose the existing PNG as
   fallback, or the fresh cleared map-render captured at encounter entry. */
#battle.active:has(.battle-arena[data-environment="forest"]){
  --battle-floor-art:var(--battle-live-art,url("./assets/battle-backgrounds/floor-01-forest.png"))!important;
}
#battle.active:has(.battle-arena[data-environment="water"]){
  --battle-floor-art:var(--battle-live-art,url("./assets/battle-backgrounds/floor-02-water.webp"))!important;
}
body[data-screen="battle"] #battle.active.battle-ui-preview:has(.battle-arena:is([data-environment="forest"],[data-environment="water"])){
  background-image:linear-gradient(180deg,#00101b26 0%,#03101c30 48%,#00111fdb 100%),var(--battle-floor-art)!important;
  background-size:cover!important;background-position:center center!important;background-repeat:no-repeat!important;
}
body[data-screen="battle"] #battle.active.battle-ui-preview .battle-arena:is([data-environment="forest"],[data-environment="water"]){
  background-image:linear-gradient(90deg,#02142172 0%,#02142120 27%,#02142112 67%,#02142160 100%)!important;
  background-color:transparent!important;
}
body[data-screen="battle"] #battle #battle-commands button.command-option[data-skill]{
  display:flex!important;align-items:center!important;flex-flow:row nowrap!important;
  gap:clamp(3px,.48vw,8px)!important;white-space:nowrap!important;
}
body[data-screen="battle"] #battle #battle-commands button.command-option[data-skill]>.skill-command-name{
  flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
}
body[data-screen="battle"] #battle #battle-commands button.command-option[data-skill]>small{
  display:inline-block!important;position:static!important;margin:0 0 0 auto!important;transform:none!important;
  width:auto!important;max-width:none!important;flex:0 0 auto!important;float:none!important;
  text-align:right!important;white-space:nowrap!important;line-height:1.2!important;
  color:#dcf6fc!important;font-size:clamp(9px,.78vw,12px)!important;
}
#battle .battle-preview-primary-rail[hidden]{display:none!important}
</style>
"""
i=s.index('</style>',s.index('<style id="entrance-narrator-refinement">'))+len('</style>')
s=s[:i]+css+s[i:]
write(p,s)
