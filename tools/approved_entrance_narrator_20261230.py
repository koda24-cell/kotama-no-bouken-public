import hashlib, pathlib, sys
root=pathlib.Path(sys.argv[1])
approved={
"index.html":{"cca3776298cebf0c9ae8451c169be53855434f738b50b38efa03888f3ec530ab","3494c923a9288c315d6a930a555d86a492522a9f390c17f38b4186d119090e15"},
"script.js":{"ac3de99f01705021d9acd0aae3617a030fc2b427c05509ce8ef36e336281eb60","ce0beb1dadf2ef69fbee81c0f8920de351db8bfac1231854988eb7d530fca48f"},
"field/field-dialog.js":{"9de20a1b56d17599c595352380a9335d2aaafe00810b9c960f5f967281d813de"},
}
def read(name):
    p=root/name;b=p.read_bytes();h=hashlib.sha256(b).hexdigest()
    assert h in approved[name],(name,h)
    return p,b.decode()
def replace(s,old,new):
    assert s.count(old)==1,(old[:100],s.count(old))
    return s.replace(old,new)
def write(p,s):
    p.write_bytes(s.encode());print(p.name,len(s.encode()),hashlib.sha256(s.encode()).hexdigest())
p,s=read('field/field-dialog.js')
start=s.index('// Layered exterior staging')
end=s.index('function fieldEntranceLayer',start)
s=s[:start]+'''// Entrance staging preserves the original scenery and distant guard.
// Conversation portraits are shown one speaker at a time, not party backs.
const FIELD_ENTRANCE_ILLUSTRATED_SCENES = new Set(["prologue", "story-6f-first-gate"]);
const FIELD_ENTRANCE_ASSETS = "./assets/story-processed/entrance-layers-20261222/";
'''+s[end:]
start=s.index('  const party = document.createElement("div");',s.index('function fieldEntranceBuild'))
end=s.index('  art.replaceChildren(stage);',start)
s=s[:start]+s[end:]
s=replace(s,'  if (show) fieldEntranceBuild(art);','  art.classList.remove("is-guard-speaking");\n  if (show) fieldEntranceBuild(art);')
s=replace(s,'dlg.classList.remove("has-senior-portrait","has-entrance-guard-portrait")','dlg.classList.remove("has-senior-portrait","has-entrance-guard-portrait","has-entrance-speaker-portrait")')
start=s.index('  // The layered entrance CG')
end=s.index('  dlg.classList.toggle("has-portrait"',start)
s=s[:start]+'''  // Entrance dialogue uses the existing front-facing portraits. Avoid a
  // duplicate distant guard while showing that same guard in the foreground.
  const entranceArt = $("field-scene-illustration");
  const entranceShown = !!entranceArt && !entranceArt.hidden;
  const entranceGuardSpeaking = entranceShown && line.who === "entrance-guard" && !!sp.portrait;
  entranceArt?.classList.toggle("is-guard-speaking", entranceGuardSpeaking);
  dlg.classList.toggle("has-entrance-guard-portrait", entranceGuardSpeaking);
  dlg.classList.toggle("has-entrance-speaker-portrait", entranceShown && !!sp.portrait);
'''+s[end:]
write(p,s)
p,s=read('script.js')
s=replace(s,'function typeDialogueText(el,text){','function typeDialogueText(el,text,options={}){')
s=replace(s,'  const baseMs=dialogueSpeedMs();','  const baseMs=dialogueSpeedMs()*(options.narrator?1.65:1);')
s=replace(s,'    el.innerHTML=furiganaHtml(source);\n    resolveDone();','    el.innerHTML=options.narrator?escapeHtmlText(source):furiganaHtml(source);\n    resolveDone();')
s=replace(s,'typing=false;el.innerHTML=furiganaHtml(source);resolveDone();','typing=false;el.innerHTML=options.narrator?escapeHtmlText(source):furiganaHtml(source);resolveDone();')
start=s.index('    // Floor-entry story: each character rises/fades')
end=s.index('    if(run!==storyRun||storySkip)break;\n    text.classList.remove("story-text-enter")',start)
s=s[:start]+'''    // Narrator: true sequential reveal, with a fixed text layout.
    // Use the existing dialogue-speed preference and pauses, not per-glyph motion.
    const narrator=["forest-intro","goblin-intro","wolf-intro","dragon-intro","maou-intro"].includes(event.id);
    text.classList.remove("story-text-fade","story-text-enter");
    if(narrator){
      const typing=typeDialogueText(text,line.body,{narrator:true});
      storyTyping=typing;
      await typing.done;
      if(storyTyping===typing)storyTyping=null;
      if(run!==storyRun||storySkip)break;
      await storySleep(Math.max(2400,Math.min(4200,line.body.length*65)));
    }else{
      text.textContent=line.body;
      void text.offsetWidth;text.classList.add("story-text-enter");
      if(run!==storyRun||storySkip)break;
      await storySleep(3200);
    }
'''+s[end:]
write(p,s)
p,s=read('index.html')
s=replace(s,'let timeout, failed=false, tipTimer=null, lastTip=-1, tipBag=[];','let timeout=null, failed=false, tipTimer=null, lastTip=-1, tipBag=[], visibleWait=0;')
s=replace(s,"    function hide(){stopTips();clearTimeout(timeout);const el=get();if(el){el.hidden=true;delete el.dataset.loadState;}}",'''    function stopWatch(){clearInterval(timeout);timeout=null;}
    function hide(){stopTips();stopWatch();visibleWait=0;const el=get();if(el){el.hidden=true;delete el.dataset.loadState;}}
    function watchRecovery(){
      stopWatch();visibleWait=0;
      let last=performance.now();
      timeout=setInterval(()=>{
        const el=get(), now=performance.now(), delta=Math.min(1000,now-last);last=now;
        if(!el||el.hidden){stopWatch();return;}
        // Background 3D setup may run throughout narration and guard dialogue.
        // Only count time the player actually sees the loader.
        if(document.hidden||document.body.hasAttribute('data-first-field-cover')||
           document.querySelector('#field-dialog:not([hidden]),#story-event:not([hidden])')||
           getComputedStyle(el).visibility==='hidden')return;
        visibleWait+=delta;
        if(visibleWait<(failed?6000:60000))return;
        const actions=el.querySelector('[data-loading-recovery]');
        if(!failed){
          const label=el.querySelector('[data-loading-stage]');
          if(label)label.textContent+=' · 読み込み待機中';
          el.dataset.loadState='waiting';
        }
        if(actions)actions.hidden=false;
        stopWatch();
      },500);
    }''')
s=replace(s,'''      clearTimeout(timeout);
      timeout=setTimeout(()=>{if(el.hidden||failed)return;const label=el.querySelector('[data-loading-stage]');if(label)label.textContent+=' · 読み込み待機中';el.dataset.loadState='waiting';if(actions)actions.hidden=false;},30000);''','      watchRecovery();')
s=replace(s,'      clearTimeout(timeout);failed=true;','      failed=true;')
s=replace(s,"      const actions=el.querySelector('[data-loading-recovery]');if(actions)actions.hidden=false;\n    }","      const actions=el.querySelector('[data-loading-recovery]');if(actions)actions.hidden=true;\n      watchRecovery();\n    }")
s=replace(s,'aria-label="石造りの迷宮入口を前に、番人と向かい合うコタマたち" data-entrance-state="both"','aria-label="石造りの迷宮入口と番人" data-entrance-state="guard"')
# update version tokens regardless of previous public/private cache key
import re
for file in ('script.js','field/field-dialog.js'):
    pattern=r'(src="\./'+re.escape(file)+r'\?v=)[^"]+'
    s,n=re.subn(pattern,r'\g<1>20261230-entrance-narrator',s);assert n==1,(file,n)
css="""
<style id="entrance-narrator-refinement">
/* Hover uses the same adopted framing, with a distinct warm illuminated face
   and full-rim glow. The normal state stays quiet; no layout shift. */
body[data-screen="home"]:not([data-town-intro]) #home .home-actions #start-button:is(:hover,:focus-visible,:active):not(:disabled):not([aria-disabled="true"]){
  color:#fffbea!important;
  background:var(--departure04-frame) center/100% 100% no-repeat,
    radial-gradient(ellipse at 50% 50%,#d696384d 0%,#c17a262c 42%,transparent 80%),
    linear-gradient(180deg,#484032f5,#17232cee 44%,#302b23f5)!important;
  text-shadow:0 1px 2px #0b0a08,0 0 8px #fff4cfb0,0 0 18px #f3b65370!important;
  filter:brightness(1.30)!important;
}
body[data-screen="home"]:not([data-town-intro]) #home .home-actions #start-button:is(:hover,:focus-visible,:active):not(:disabled):not([aria-disabled="true"])::before{
  opacity:1!important;background-size:70% 2px,70% 2px,62% 22px,62% 22px!important;
  filter:brightness(1.25);
}
body[data-screen="home"]:not([data-town-intro]) #home .home-actions:has(#start-button:is(:hover,:focus-visible,:active):not(:disabled):not([aria-disabled="true"]))::after{
  opacity:1;filter:brightness(1.4) drop-shadow(0 0 3px #fff1bd) drop-shadow(0 0 9px #f5b85edb) drop-shadow(0 0 17px #db9f4c80);
}
#field #field-scene-illustration .field-entrance-party{display:none!important}
#field #field-scene-illustration.is-guard-speaking .field-entrance-guard{visibility:hidden!important}
#field #field-dialog.has-entrance-speaker-portrait:not(.is-choice){
  overflow:visible!important;
}
#field #field-dialog.has-entrance-speaker-portrait:not(.is-choice) .field-dialog-portrait{
  display:block!important;position:absolute!important;left:auto!important;top:auto!important;
  right:3%!important;bottom:calc(100% - 5px)!important;
  width:min(31vw,460px)!important;height:min(66dvh,720px)!important;
  max-width:none!important;max-height:none!important;overflow:visible!important;
  border:none!important;background:none!important;box-shadow:none!important;
  filter:drop-shadow(0 10px 18px #071218ad);pointer-events:none;
}
#field #field-dialog.has-entrance-speaker-portrait:not(.is-choice) .field-dialog-portrait img{
  display:block!important;width:100%!important;height:100%!important;
  object-fit:contain!important;object-position:center bottom!important;
  max-width:none!important;max-height:none!important;transform:none!important;
}
#field #field-dialog.has-entrance-speaker-portrait:not(.is-choice) .field-dialog-body{padding-right:0!important}
#field #field-dialog:not(.is-choice) .field-dialog-next{
  animation:none!important;transition:none!important;opacity:.82!important;transform:none!important;
  color:#e6d5ac!important;
}
#field #field-dialog .field-dialog-next[hidden]{display:none!important}
body:has(#field-dialog:not([hidden])) #kotama-3d-loading,body:has(#story-event:not([hidden])) #kotama-3d-loading{
  visibility:hidden!important;pointer-events:none!important
}
#story-event[data-floor-entry-story] .story-event-text .dialogue-char-new{
  animation:none!important;opacity:1!important;transform:none!important;filter:none!important
}
#story-event[data-floor-entry-story] .story-event-text .dialogue-char-rest{visibility:hidden!important;opacity:0!important}
@media(orientation:landscape) and (max-height:600px){
  #field #field-dialog.has-entrance-speaker-portrait:not(.is-choice) .field-dialog-portrait{
    width:min(33vw,300px)!important;height:65dvh!important;right:2%!important;
  }
}
</style>
"""
assert s.count('<style id="home-layout-harmony">')==1
i=s.index('</style>',s.index('<style id="home-layout-harmony">'))+len('</style>')
s=s[:i]+css+s[i:]
write(p,s)
