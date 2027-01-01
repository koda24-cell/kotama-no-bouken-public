
/* Midnight expedition · presentation only. Field movement, sight, marks and
   dialogue stay under the field engine's control. */
;(() => {
  "use strict";
  const id = name => document.getElementById(name);
  const root = id("field");
  if (!root || window.KotamaExpeditionHUD) return;
  const motion = () => document.body.hasAttribute("data-city-motion");
  const rose = '<svg viewBox="0 0 64 64" aria-hidden="true" class="exp-rose" stroke="currentColor" fill="none"><circle cx="32" cy="32" r="25" stroke-dasharray="1 3"/><circle cx="32" cy="32" r="21"/><path d="M16 16 32 23 48 16 41 32 48 48 32 41 16 48 23 32Z" opacity=".56"/><path d="M32 2 39 25 60 32 39 39 32 62 25 39 4 32 25 25Z"/><path fill="currentColor" d="M32 2V32L25 25ZM60 32H32L39 25ZM32 62V32L39 39ZM4 32H32L25 39Z"/><path fill="#092130" d="M32 19 43 32 32 45 21 32Z"/><path fill="#9bfff3" d="M32 26 36 32 32 38 28 32Z"/></svg>';
  const bell = '<svg viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M13 8Q16 1 19 8M5 23Q9 21 9 16C9 5 23 5 23 16Q23 21 27 23ZM13 25Q16 30 19 25M13 13 12 17"/><path d="M4 9 6 6M28 9 26 6"/></svg>';
  const needle = '<svg viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.35"><circle cx="16" cy="16" r="13"/><path fill="#92fbed" d="M16 4 20 19 16 17 12 19Z"/><path d="M16 28 19 20 16 22 13 20Z"/></svg>';
  const directions = {up:[0,"北"], right:[90,"東"], down:[180,"南"], left:[270,"西"]};
  let tile = "", heading = "", angle = 0, installed = false;
  let previous = new Map(), arriving = false, mapKey;
  const put = (el, text) => { if (el.textContent !== text) el.textContent = text; };

  function play(el,frames,duration,delay=0) {
    if (el?.animate && motion()) el.animate(frames,{duration,delay,fill:"backwards",easing:"cubic-bezier(.18,.78,.2,1)"});
  }
  function chime() {
    play(id("exp-clue").querySelector("svg"),[{rotate:"-20deg"},{rotate:"12deg"},{rotate:"-7deg"},{rotate:"0deg"}],930);
  }
  function reveal() {
    if (!motion()) return;
    play(id("field-location"),[{opacity:.2,translate:"-20px 0"},{opacity:1,translate:"0 0"}],540);
    play(id("field-location").querySelector(".exp-rose"),[{scale:".6",rotate:"-85deg"},{scale:"1",rotate:"0deg"}],860);
    play(id("field-map-rail"),[{opacity:0,translate:"12px -7px"},{opacity:1,translate:"0 0"}],540,65);
    for (const el of id("field-party-hud").children)
      play(el,[{translate:"0 13px",opacity:.2},{translate:"0 0",opacity:1}],430,50+48*Number(el.style.order));
    chime();
  }

  function resonance(trail) {
    const clue=id("exp-clue");
    const near=trail.remaining!==null&&trail.remaining<=2;
    const meter=id("exp-resonance");
    meter.hidden=trail.remaining===null;
    meter.style.setProperty("--walk",trail.walkFraction);
    if(near!==clue.classList.contains("exp-near")){
      clue.classList.toggle("exp-near",near);
      if(near){
        chime();
        play(id("exp-clue-title"),[{color:"#fff9d3",textShadow:"0 0 12px #ffdb84"},{color:"#ffdf9c"}],780);
      }
    }
    clue.title=near?"鈴の音が近い　／　記録を開く":"探索の記録を開く";
  }
  function inscribe(){
    showTrail();
    if(!installed||!fieldIsActive())return;
    const clue=id("exp-clue"), mark=id("exp-clue-steps").querySelectorAll(".found");
    const stop=mark[mark.length-1];
    if(!stop||clue.hidden)return;
    const noted=window.KotamaTrail.records().filter(x=>x.floor===fieldFloorNumber(fieldState.area,fieldState.floor)).at(-1);
    if(!noted)return;
    const notice=id("exp-noted");
    put(notice,"旅の記録　✧　"+noted.title);
    notice.hidden=false;
    clearTimeout(noteTimer);
    noteTimer=setTimeout(()=>notice.hidden=true,2550);
    play(notice,[{opacity:0,translate:"0 -7px"},{opacity:1,translate:"0 0"}],370,180);
    play(stop,[{scale:"3.4",opacity:.2},{scale:".8",opacity:1},{scale:"1"}],480,220);
    if(!motion())return;
    const spark=document.createElement("span");
    spark.className="exp-note-star";
    clue.append(spark);
    const parent=clue.getBoundingClientRect(),r=stop.getBoundingClientRect(),x=innerWidth*.45-r.x,y=innerHeight*.68-r.y;
    spark.style.left=r.x+r.width/2-parent.left+"px";
    spark.style.top=r.y+r.height/2-parent.top+"px";
    const a=spark.animate([{translate:x+"px "+y+"px",opacity:0,scale:".6"},
      {translate:x*.38+"px "+y*.7+"px",opacity:1,scale:"1.4",offset:.46},
      {translate:"0 0",opacity:1,scale:"1",offset:.85},
      {translate:"0 0",opacity:0,scale:".1"}],{duration:520,easing:"ease-out"});
    a.oncancel=a.onfinish=()=>spark.remove();
  }
  let noteTimer;

  function showTrail() {
    if (!installed || !fieldIsActive()) return;
    const clue = id("exp-clue"), trail = window.KotamaTrail?.current();
    clue.hidden = !trail;
    if (clue.hidden) return;
    resonance(trail);
    const { done, total } = trail;
    const title=done===total?"帰り鈴":trail.title;
    const hint=done===total?"この階の記録を読み返す":trail.hint;
    put(id("exp-clue-title"),title);
    put(id("exp-clue-hint"),hint);
    const steps = id("exp-clue-steps");
    if (steps.dataset.stage !== done+"/"+total) {
      if (steps.dataset.stage) chime();
      steps.dataset.stage = done+"/"+total;
      steps.replaceChildren();
      for (let n=0; n<total; ++n) {
        const mark = document.createElement("i");
        if (n < done) mark.className = "found";
        steps.appendChild(mark);
      }
    }
    clue.setAttribute("aria-label", title+"　"+hint+"　"+(clue.classList.contains("exp-near")?"鈴の音が近い　":"")+done+"件 / "+total+"件　記録を開く");
  }

  function navigate(a, x, y, dir) {
    if (!installed) return;
    if (arriving && field3DInputReady() && !fieldState.lock && !fieldDialogAdvance && !fieldChoiceState) {
      arriving = false;
      reveal();
    }
    if (dir !== heading && directions[dir]) {
      const [target, face] = directions[dir];
      angle += ((target - angle) % 360 + 540) % 360 - 180;
      heading = dir;
      id("exp-orientation").style.setProperty("--angle", angle+"deg");
      put(id("exp-heading"),face);
    }
    const here = a.key+"/"+x+"/"+y;
    if (tile === here) return;
    tile = here;
    const rate = fieldExploredRate(a);
    put(id("exp-rate"),"踏破 "+rate+"%");
    showTrail();
  }

  function adornParty() {
    const box = id("field-party-hud");
    const rows = window.kotamaPartyHudLayout(getParty());
    const next = new Map();
    [...box.children].forEach((member,index) => {
      if (!rows[index]) return;
      const {c, row, slot} = rows[index];
      const {id:key,name,hp,sp,maxSp} = c, {maxHp} = effectiveStats(c);
      const old = previous.get(key);
      member.dataset.partyId = key;
      member.style.order = (row === "rear" ? 3 : 0) + slot;
      const position = row === "rear" ? "後衛" : "前衛";
      const dead = hp <= 0;
      member.setAttribute("aria-label", position+" "+name+" Lv."+levelOf(c)+(dead?" 戦闘不能":"")+" HP "+hp+"/"+maxHp+" SP "+sp+"/"+maxSp);
      member.classList.toggle("exp-critical",!dead && hp <= maxHp*.25);
      const badge = document.createElement("span");
      badge.className = "exp-row";
      badge.textContent = dead ? "戦闘不能" : position;
      member.querySelector(".kph-name").prepend(badge);
      ["hp","sp"].forEach((stat,i) => {
        const gauge = member.querySelector(".kph-"+stat+" i");
        const amount = parseFloat(gauge.style.width);
        if (motion() && gauge.animate && old && old[i] !== amount) {
          gauge.animate([{width:old[i]+"%"},{width:amount+"%"}],{duration:480,easing:"cubic-bezier(.2,.7,.25,1)"});
          member.querySelector(".kph-"+stat+"-label b").animate([
            {color:amount < old[i] ? "#ff917a" : "#99ffdf", textShadow:"0 0 8px currentColor"},
            {color:"#faf7ed", textShadow:"none"}
          ],{duration:720});
        }
      });
      next.set(key,[Math.max(0,hp)/Math.max(1,maxHp)*100,Math.max(0,sp)/Math.max(1,maxSp)*100]);
    });
    previous = next;
  }

  function syncAction() {
    const button = id("exp-action");
    const object = fieldState.nearKey && fieldFacingObject();
    const guide = id("field-tutorial-event");
    if (guide) guide.hidden = object?.kind!=="tutorial";
    button.hidden = !object || object.kind==="tutorial";
    if (!button.hidden) {
      const action = object.kind==="npc" ? "話す" : "調べる";
      const name = object.hidden ? "" : object.name;
      put(button.querySelector("span"), (name ? name+"　" : "")+action);
    }
    id("exp-commands").classList.toggle("has-target",!!object);
  }

  // Canvas focus offers a tile-by-tile alternative to the pointer. Keep
  // selection, fog, save behaviour and erasing in the existing map handler.
  function bindCursor(wrap,canvas,tools) {
    const cursor = document.createElement("i");
    cursor.className = "exp-map-cursor";
    cursor.setAttribute("aria-hidden","true");
    cursor.hidden = true;
    wrap.append(cursor);
    const note = tools.querySelector("p");
    const instruction = note.textContent;
    let x=0, y=0, place="", keyboard=false;
    const reset = () => {
      keyboard = false;
      cursor.hidden = true;
      put(note,instruction);
    };
    function point(tx,ty,fromKeys) {
      const a = fieldMapViewArea();
      if (!a || !canvas.offsetWidth) return;
      keyboard = fromKeys;
      place = a.key;
      x = Math.min(a.w-1,Math.max(0,tx));
      y = Math.min(a.h-1,Math.max(0,ty));
      const w = canvas.offsetWidth/a.w, h = canvas.offsetHeight/a.h;
      const left = canvas.offsetLeft+w*x, top = canvas.offsetTop+h*y;
      Object.assign(cursor.style,{left:left+"px",top:top+"px",width:w+"px",height:h+"px"});
      cursor.hidden = false;
      const item = tools.querySelector('button[aria-pressed="true"]')?.title || "";
      const label = "座標 "+(x+1)+", "+(y+1)+"　"+item;
      put(note,label);
      if (fromKeys) {
        wrap.setAttribute("aria-label",label+"　矢印キーで移動、Enterで書き込み");
        if (left<wrap.scrollLeft) wrap.scrollLeft=left;
        if (top<wrap.scrollTop) wrap.scrollTop=top;
        if (left+w>wrap.scrollLeft+wrap.clientWidth) wrap.scrollLeft=left+w-wrap.clientWidth;
        if (top+h>wrap.scrollTop+wrap.clientHeight) wrap.scrollTop=top+h-wrap.clientHeight;
      }
    }
    function start() {
      const a = fieldMapViewArea(), p = fieldPlayerTile();
      point(fieldMapView ? Math.floor(a.w/2) : p.tx,fieldMapView ? Math.floor(a.h/2) : p.ty,true);
    }
    canvas.addEventListener("pointermove",event=>{
      if (event.pointerType==="touch") return;
      const a=fieldMapViewArea(), r=canvas.getBoundingClientRect();
      if (!a || !r.width || !r.height) return;
      const tx=Math.floor((event.clientX-r.left)*a.w/r.width), ty=Math.floor((event.clientY-r.top)*a.h/r.height);
      if (x!==tx || y!==ty || cursor.hidden || keyboard) point(tx,ty,false);
    });
    canvas.addEventListener("pointerleave",()=>{ if (!keyboard) reset(); });
    wrap.addEventListener("focus",()=>{if (wrap.matches(":focus-visible")) start();});
    wrap.addEventListener("blur",reset);
    if (window.ResizeObserver) new ResizeObserver(()=>{
      if (cursor.hidden) return;
      if (!fieldState.mapOpen || fieldMapViewArea()?.key!==place) reset();
      else point(x,y,keyboard);
    }).observe(canvas);
    return event => {
      const key=event.key;
      const step = {ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0]}[key];
      const apply = (key==="Enter" || key===" ") && event.target===wrap;
      if (!step && !apply) return false;
      event.preventDefault();
      event.stopPropagation();
      if (event.target!==wrap) wrap.focus({preventScroll:true});
      if (cursor.hidden || place!==fieldMapViewArea()?.key) start();
      if (step) point(x+step[0],y+step[1],true);
      else if (!event.repeat) {
        const r = cursor.getBoundingClientRect();
        canvas.dispatchEvent(new MouseEvent("click",{clientX:r.left+r.width/2,clientY:r.top+r.height/2}));
      }
      return true;
    };
  }

  function handleKeys(e) {
    if (!fieldIsActive() || e.defaultPrevented || e.isComposing || e.altKey || e.ctrlKey || e.metaKey ||
      fieldFirstIntroActive() || fieldDialogAdvance || fieldChoiceState || fieldModalOpen() || !field3DInputReady()) return;
    const map = id("field-fullmap");
    const key = e.key.toLowerCase();
    const target = e.target instanceof Element ? e.target : document.activeElement;
    if (!target) return;
    if (fieldState.mapOpen && mapKey(e)) return;
    if (fieldState.mapOpen && key === "tab") {
      const items = [...map.querySelectorAll('button:not(:disabled), summary, [tabindex="0"]')].filter(el=>el.getClientRects().length);
      if (!items.length) return;
      const end = items.length-1, i = items.indexOf(target);
      if (i < 0 || (e.shiftKey ? i===0 : i===end)) {
        e.preventDefault(); items[e.shiftKey?end:0].focus();
      }
      return;
    }
    if ((key==="enter" || key===" ") && target.matches("button,summary") &&
        (fieldState.mapOpen ? map.contains(target) : root.contains(target) || target.id==="adventure-fullscreen") &&
        target.matches(":focus-visible")) {
      // The original global Enter shortcut must not close a map whose tools
      // the player just reached by Tab. Keep native button activation.
      e.stopPropagation(); return;
    }
    if (fieldState.mapOpen) {
      if (key==="+" || key==="=" || key==="-") {
        e.stopPropagation(); e.preventDefault();
        id(key==="-" ? "field-map-zoom-out" : "field-map-zoom-in").click();
      }
      return;
    }
    if (key==="i" && !e.repeat && !fieldState.lock && !target.closest('input,textarea,select,[contenteditable]')) {
      e.stopPropagation(); e.preventDefault();
      id("field-inventory-open").click();
    }
  }

  function install() {
    if (installed) return;
    const inv = id("field-inventory-open");
    inv.setAttribute("aria-keyshortcuts","I");
    inv.setAttribute("aria-label","インベントリを開く");
    inv.setAttribute("title","インベントリを開く（I）");
    inv.insertAdjacentHTML("beforeend",'<kbd aria-hidden="true">I</kbd>');
    const location = id("field-location");
    location.insertAdjacentHTML("afterbegin",rose);
    location.insertAdjacentHTML("beforeend",'<button type="button" id="exp-clue" title="探索の記録を開く" hidden>'+bell+'<span id="exp-clue-title"></span><span id="exp-clue-steps" aria-hidden="true"></span><span id="exp-clue-hint"></span></button>');
    id("exp-clue").insertAdjacentHTML("beforeend",'<span aria-hidden="true" id="exp-resonance"></span><span role="status" id="exp-noted" hidden></span>');
    id("exp-clue").addEventListener("click",()=>id("exp-noted").hidden=true);
    id("exp-clue").onclick = () => openFieldInventory("field-inventory-mission-tab");
    put(id("field-danger").querySelector(".danger-label"),"敵の気配");

    const rail = id("field-map-rail");
    const title = rail.querySelector("strong");
    title.innerHTML = '<span id="exp-orientation">'+needle+'<span id="exp-heading"></span></span><span id="exp-rate"></span>';
    rail.insertAdjacentHTML("beforeend",'<button type="button" id="exp-atlas" aria-keyshortcuts="M" aria-controls="field-fullmap" title="全体地図を開く（M）" aria-label="全体地図を開く"><span><span class="exp-whole">全体</span>地図</span> <kbd aria-hidden="true">M</kbd></button>');
    id("exp-atlas").onclick = () => fieldToggleFullMap(true);
    const mini = id("field-minimap");
    mini.title = "全体地図を開く（M）";
    const full = id("field-fullmap");
    full.setAttribute("aria-modal","true");
    full.tabIndex = -1;
    const close = id("field-fullmap-close");
    close.innerHTML = '<span aria-hidden="true">×</span> 閉じる';
    const mapTools = id("field-map-tools");
    put(mapTools.querySelector("strong"),"地図の書き込み");
    put(mapTools.querySelector("p"),"記号を選び、地図のマスに置く");
    const wrap = id("field-map-canvas-wrap");
    wrap.tabIndex = 0;
    wrap.setAttribute("aria-label","探索地図　拡大・縮小は ＋ / －");
    wrap.insertAdjacentHTML("beforeend",rose);
    const canvas = id("field-fullmap-canvas");
    mapKey = bindCursor(wrap,canvas,mapTools);
    canvas.title = "矢印キーでマスを選び、Enterで書き込み";
    canvas.addEventListener("click",e=>{
      if (!motion() || !fieldState.mapOpen || !wrap.animate) return;
      const r = wrap.getBoundingClientRect(), spark = document.createElement("i");
      spark.className = "exp-ink";
      spark.style.left = e.clientX-r.left+wrap.scrollLeft+"px";
      spark.style.top = e.clientY-r.top+wrap.scrollTop+"px";
      wrap.appendChild(spark);
      spark.animate([{opacity:1,transform:"scale(.4) rotate(45deg)"},{opacity:0,transform:"scale(1.55) rotate(135deg)"}],{duration:420,easing:"ease-out"}).onfinish = () => spark.remove();
    });
    new MutationObserver(() => {
      if (!full.hidden) {
        full.focus({preventScroll:true});
        play(wrap.querySelector(".exp-rose"),[{scale:".8",rotate:"-28deg"},{scale:"1",rotate:"0deg"}],920);
        play(mapTools,[{opacity:.15,translate:"15px 0"},{opacity:1,translate:"0 0"}],400);
        play(full.querySelector(".field-fullmap-head"),[{opacity:.15,translate:"0 -9px"},{opacity:1,translate:"0 0"}],400);
      } else if (fieldIsActive() && !fieldState.lock) {
        root.tabIndex = -1;
        root.focus({preventScroll:true});
      }
    }).observe(full,{attributeFilter:["hidden"]});

    root.insertAdjacentHTML("beforeend",'<div id="exp-commands"><span class="exp-keys"><kbd>W S</kbd> 前後 <kbd>A D</kbd> 旋回 <kbd>Q E</kbd> 横移動</span><button type="button" id="exp-action" hidden><kbd>Z</kbd><span></span></button></div>');
    id("exp-action").onclick = () => fieldActionPressed();
    const tutorial = id("field-tutorial-event");
    if (tutorial) {
      tutorial.insertAdjacentHTML("afterbegin",'<kbd aria-hidden="true">Z</kbd>');
      id("exp-commands").appendChild(tutorial);
    }
    new MutationObserver(syncAction).observe(id("field-action"),{attributeFilter:["aria-label"]});
    syncAction();
    const party = id("field-party-hud");
    new MutationObserver(adornParty).observe(party,{childList:true});
    adornParty();
    document.addEventListener("keydown",handleKeys,true);
    installed = true;
  }

  function enter() {
    if (!id("field-map-rail")) return;
    install();
    syncAction();
    id("exp-noted").hidden=true;
    tile = heading = "";
    arriving = true;
    const {tx,ty} = fieldPlayerTile();
    navigate(fieldArea(),tx,ty,fieldState.dir);
  }
  window.KotamaExpeditionHUD = {navigate};
  document.addEventListener("field:enter",enter);
  document.addEventListener("field:resonance",showTrail);
  document.addEventListener("field:trail",inscribe);
  document.addEventListener("field:dialog:close",showTrail);
  if (document.body.dataset.screen === "field" && id("field-map-rail")) enter();
})();
