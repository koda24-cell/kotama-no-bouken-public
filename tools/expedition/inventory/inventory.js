/* The night ledger. The game still owns inventory, ability costs, saves and all confirmations. */
const ExpeditionLedger = (() => {
  const dlg=$("field-inventory-dialog"), list=$("field-inventory-list");
  const tabs=[...dlg.querySelectorAll(":scope > nav > button")];
  const names=["BAG","PROFILE","FIELD SKILLS","FORMATION","SKILL TREE","JOURNAL","SOUND"];
  const paths=[
    "M4 9h16l1 11H3L4 9Zm2 0V6l6-3 6 3v3M3.5 13l8.5 2 8.5-2M12 12v6",
    "M9 4l3-2 3 2 1 5-4 5-4-5 1-5ZM2 20l2-5 4-2 4 6 4-6 4 2 2 5-10 2Z",
    "M12 2v20M2 12h20M12 5l3 4 4 3-4 3-3 4-3-4-4-3 4-3Zm-8 0 2 2m12 10 2 2M4 19l2-2M18 7l2-2",
    "M12 2l4 5-4 5-4-5ZM6 11l4 5-4 5-4-5Zm12 0 4 5-4 5-4-5Z",
    "M12 2l3 3-3 3-3-3ZM12 8v5m-6 3 6-4 6 4M5 13l3 4-3 4-3-4Zm14 0 3 4-3 4-3-4Z",
    "M2 5q5-2 10 2 5-4 10-2v14q-5-2-10 2-5-4-10-2ZM12 7v14M5 10l4 1m-4 3 4 1m6-4 4-1m-4 5 4-1",
    "M3 9h4l6-5v16l-6-5H3Zm13-1q4 4 0 8m3-11q6 7 0 14"
  ];
  const emblem=(i)=>'<svg aria-hidden="true" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.35" stroke-linejoin="round" stroke-linecap="round"><path d="'+paths[i]+'"/></svg>';
  const crown=document.createElement("header");
  crown.className="nocturne-head";
  crown.innerHTML='<span></span><div class="nocturne-faces" role="group" aria-label="仲間"></div><small></small>';
  const faces=crown.querySelector("div");
  const active=()=>state.screen==="field" && dlg.open;
  const motion=()=>!reducedCityMotion();
  const animate=(el,frames,time=390,delay=0)=>{
    if(el&&motion())el.animate(frames,{duration:time,delay,easing:"cubic-bezier(.18,.78,.22,1)",fill:"backwards"});
  };
  const reveal=el=>animate(el,[{translate:"0 10px",opacity:.18},{translate:"0 0",opacity:1}]);
  let tab=-1, category=0, selected="";
  const fresh=new Set();
  let lastFlags, vitalSigns;
  document.addEventListener("field:enter",()=>{
    if(lastFlags===fieldState.flags)return;
    lastFlags=fieldState.flags;fresh.clear();
    $("field-inventory-mission-tab").classList.remove("ledger-unread");
    $("exp-clue")?.classList.remove("ledger-unread");
  });
  document.addEventListener("field:trail",()=>{
    const records=window.KotamaTrail?.records()||[];
    const entry=records.filter(x=>x.floor===fieldFloorNumber(fieldState.area,fieldState.floor)).at(-1);
    if(!entry)return;
    fresh.add(entry.title);
    $("field-inventory-mission-tab").classList.add("ledger-unread");
    $("exp-clue")?.classList.add("ledger-unread");
  });
  const choose=(id)=>{
    if(tab===4)list.querySelector('[data-training-character="'+CSS.escape(id)+'"]')?.click();
    else if(tab===2){
      const select=$("field-skill-actor");
      select.value=id;select.dispatchEvent(new Event("change"));
    }else{
      if(tab!==1)tabs[1].click();
      list.querySelector('[data-status-id="'+CSS.escape(id)+'"]')?.click();
    }
  };
  function highlight(id){
    for(const b of faces.children){
      const pressed=b.dataset.face===id;
      b.setAttribute("aria-pressed",String(pressed));
      b.disabled=tab===4&&!list.querySelector('[data-training-character="'+CSS.escape(b.dataset.face)+'"]');
    }
  }
  function open(){
    if(!active())return;
    dlg.prepend(crown);
    dlg.setAttribute("aria-label","探索メニュー");
    tabs.forEach((b,i)=>{b.insertAdjacentHTML("afterbegin",emblem(i));b.title=b.textContent;});
    faces.innerHTML=getParty().map(c=>'<button type="button" aria-label="'+esc(c.name)+'" title="'+esc(c.name)+'" data-face="'+esc(c.id)+'"><span>'+getCharacterImage(c)+'</span></button>').join("");
    for(const b of faces.children)b.onclick=()=>choose(b.dataset.face);
    change();
    tabs[tab]?.focus({preventScroll:true});
    animate(crown,[{opacity:0,translate:"0 -8px"},{opacity:1,translate:"0 0"}]);
    [...faces.children].forEach((b,i)=>animate(b,[{scale:".7",opacity:0},{scale:"1",opacity:1}],360,i*40));
    dlg.addEventListener("close",()=>{
      crown.remove();dlg.removeAttribute("aria-label");
      tabs.forEach(b=>{b.querySelector("svg")?.remove();b.removeAttribute("title");});
      tab=-1;category=0;selected=previousHero="";vitalSigns=null;
    },{once:true});
  }
  function change(){
    if(!active())return;
    const prev=tab;
    tab=tabs.findIndex(b=>b.id===dlg.dataset.menuTab);
    crown.firstElementChild.innerHTML=emblem(tab)+'<b><small>'+names[tab]+'</small>'+esc(tabs[tab].textContent)+'</b>';
    crown.lastElementChild.textContent=tab===0?"所持数　"+$("field-inventory-count").textContent:fieldFloorLabel(fieldState.area,fieldState.floor);
    highlight("");
    list.scrollTop=0;
    if(tab===1||tab===2||tab===4){
      const id=getParty().find(c=>c.id===previousHero)?.id;
      if(id)choose(id);
      else if(tab===2){
        const caster=getParty().find(c=>c.hp>0&&!isSkillRestricted(c)&&getCharacterSkills(c).some(s=>["heal","revive"].includes(s.type)));
        if(caster)choose(caster.id);
      }
      sync();
    }
    if(tab===5)journal();
    if(tab!==2)vitalSigns=null;
    if(prev!==tab)reveal(list);
  }
  let previousHero="";
  function sync(){
    if(!active())return;
    const id=tab===1?$("field-status-character")?.value:tab===2?$("field-skill-actor")?.value:tab===4?list.querySelector("[data-training-character][aria-pressed=true]")?.dataset.trainingCharacter:null;
    if(!id)return;
    previousHero=id;
    highlight(id);
    if(tab===1){
      const name=list.querySelector(".field-status-name"), person=getCharacter(id);
      if(!name||name.querySelector(".nocturne-level"))return;
      const level=name.querySelector("b");
      level.className="nocturne-level";
      const exp=levelOf(person)>=LEVEL_CAP?1:levelExpNow(person)/Math.max(1,levelExpToNext(levelOf(person)));
      level.style.setProperty("--exp",100*exp+"%");
      animate(list.querySelector(".field-status-art img"),[{translate:"5% 0",opacity:0},{translate:"0 0",opacity:1}],470);
      [...list.querySelectorAll(".field-status-info > *")].forEach((e,i)=>animate(e,[{opacity:0,translate:"-14px 0"},{opacity:1,translate:"0 0"}],300,i*27));
    }
    if(tab===2)skills(getCharacter(id));
  }
  function skills(actor){
    const box=$("field-skill-options");
    if(!box||box.querySelector(".nocturne-targets"))return;
    const party=getParty(), actorInfo=document.createElement("header");
    const previous=vitalSigns;
    vitalSigns=new Map(party.map(c=>[c.id,c.hp]));
    const restored=party.filter(c=>previous?.get(c.id)<c.hp);
    actorInfo.innerHTML=getCharacterImage(actor)+'<h3>'+esc(actor.name)+'</h3>';
    if(box.firstElementChild)actorInfo.append(box.firstElementChild);
    box.prepend(actorInfo);
    const targetList=document.createElement("section");targetList.className="nocturne-targets";
    targetList.innerHTML="<h3>仲間の状態</h3>"+party.map(c=>{
      const max=effectiveStats(c).maxHp;
      return '<div><span>'+esc(c.name)+'</span><b>HP　'+c.hp+' / '+max+'</b><progress max="'+max+'" value="'+c.hp+'"></progress></div>';
    }).join("");
    for(const row of box.querySelectorAll(":scope>div")){
      const select=row.querySelector("select"), use=row.querySelector("button");
      select.setAttribute("aria-label",use.textContent+"の対象");
      if(!select.options.length){
        select.hidden=true;
        const hint=document.createElement("small");
        hint.textContent=use.dataset.uiReason||"対象なし";
        hint.id="ledger-reason-"+Array.from(box.children).indexOf(row);
        row.append(hint);
        use.setAttribute("aria-describedby",hint.id);
      }
      else row.prepend(select);

    }
    const noSkills=box.querySelector(":scope > p");
    if(noSkills){
      const helper=party.find(c=>c.hp>0&&!isSkillRestricted(c)&&getCharacterSkills(c).some(skill=>
        c.sp>=skill.cost && (
          (skill.type==="heal" && party.some(t=>t.hp>0&&t.hp<effectiveStats(t).maxHp)) ||
          (skill.type==="revive" && party.some(t=>t.hp<=0))
        )
      ));
      if(helper){
        const jump=document.createElement("button");
        jump.type="button";
        jump.className="ledger-helper";
        jump.textContent=helper.name+"のスキルへ";
        jump.onclick=()=>{
          choose(helper.id);
          box.querySelector("select:not([hidden]),button:enabled")?.focus({preventScroll:true});
        };
        noSkills.append(jump);
      }
    }
    box.append(targetList);
    if(!restored.length){reveal(box);return;}
    const result=document.createElement("output");
    result.className="ledger-restored";
    result.textContent=restored.map(c=>c.name+"　HP ＋"+(c.hp-previous.get(c.id))).join("　");
    actorInfo.append(result);
    for(const c of restored){
      const row=targetList.children[party.indexOf(c)+1];
      const meter=row.querySelector("progress");
      const fraction=(c.hp-previous.get(c.id))/meter.max;
      row.style.setProperty("--gain",fraction*100+"%");
      row.style.setProperty("--from",previous.get(c.id)/meter.max*100+"%");
      meter.classList.add("ledger-gain");
      animate(row,[{color:"#ffef9e",scale:"1.04",filter:"brightness(1.9)"},{color:"#afe6cd",scale:"1",filter:"brightness(1)"}],680);
    }
    reveal(result);
  }
  function journal(){
    const trail=window.KotamaTrail?.current(), records=window.KotamaTrail?.records()||[];
    const left=document.createElement("section"), right=document.createElement("section");
    const pageOrder=[...records].reverse().sort((a,b)=>Number(fresh.has(b.title))-Number(fresh.has(a.title)));
    left.className="nocturne-purpose";right.className="nocturne-journal";
    left.append(...list.childNodes);
    right.innerHTML='<h3>旅の記録 <small>'+records.length+' 件</small></h3>'+
      (trail&&trail.hint?'<header><b>'+esc(trail.title)+'</b><p>'+esc(trail.hint)+'</p></header>':'')+
      (records.length?pageOrder.map(x=>'<article'+(fresh.has(x.title)?' class="ledger-new"':'')+'><small>' +Number(x.floor)+'F</small><b>'+esc(x.title)+'</b><p>'+esc(x.text)+'</p></article>').join(""):'<p>道中の出来事が、ここに書き留められます。</p>');
    list.append(left,right);
    fresh.clear();
    $("field-inventory-mission-tab").classList.remove("ledger-unread");
    $("exp-clue")?.classList.remove("ledger-unread");
  }
  function pack(rows){
    if(state.screen!=="field")return;
    const groups=["すべて","装備","道具","素材"];
    const group=x=>x.bag===materials?3:["weapon","armor","accessory","shield"].includes(x.item?.category)?1:2;
    const grid=document.createElement("section"), detail=document.createElement("section"), bag=document.createElement("section");
    bag.className="nocturne-bag";bag.dataset.load="所持数　"+$("field-inventory-count").textContent;grid.className="nocturne-grid";detail.className="nocturne-item";
    detail.setAttribute("aria-live","polite");
    const back=list.querySelector(":scope>button"),items=[...list.querySelectorAll("[data-item-detail]")];
    const discard=[...list.querySelectorAll("[data-discard]")];
    const key=x=>group(x)+":"+x.id;
    const art=x=>window.KotamaShopArt.forLedger(x.id);
    function select(i,focus){
      const x=rows[i];selected=key(x);
      items.forEach((item,j)=>item.setAttribute("aria-pressed",String(i===j)));
      detail.innerHTML='<figure></figure><small>'+groups[group(x)]+'　／　所持数 '+x.n+'</small><h3>'+esc(x.name)+'</h3><p>'+esc(x.item?.description||x.item?.effect||(group(x)===3?"迷宮で得た素材。街の商店で売却できます。":"所持アイテム"))+'</p>';
      const figure=detail.firstElementChild;figure.append(art(x));
      if(x.item?.effect&&x.item.effect!==x.item.description)detail.insertAdjacentHTML("beforeend","<strong>"+esc(x.item.effect)+"</strong>");
      const button=discard[i];
      button.setAttribute("aria-label",x.name+"を1個捨てる");
      detail.append(button);detail.scrollTop=0;
      animate(figure.firstChild,[{scale:".73",rotate:"-9deg",opacity:.2},{scale:"1.04",offset:.67,opacity:1},{scale:"1",rotate:"0deg",opacity:1}],450);
      if(focus)items[i].focus({preventScroll:true});
    }
    items.forEach((button,i)=>{
      button.replaceChildren(art(rows[i]),document.createElement("span"),document.createElement("b"));
      button.children[1].textContent=rows[i].name;
      button.children[2].textContent="× "+rows[i].n;
      button.onclick=()=>select(i);grid.append(button);
    });
    const filters=document.createElement("section");filters.className="nocturne-filters";
    function filter(n,focus){
      category=n;
      [...filters.children].forEach((b,i)=>b.setAttribute("aria-pressed",String(i===n)));
      let rank=0;
      items.forEach((b,i)=>{
        b.hidden=!!n&&group(rows[i])!==n;
        if(!b.hidden&&rank<12)animate(b,[{opacity:.12,translate:"0 9px"},{opacity:1,translate:"0 0"}],270,rank++*22);
      });
      const idx=items.findIndex((b,i)=>!b.hidden&&key(rows[i])===selected);
      const first=idx>=0?idx:items.findIndex(b=>!b.hidden);
      if(first>=0){select(first,focus);grid.scrollTop=Math.max(0,items[first].offsetTop-grid.clientHeight+items[first].offsetHeight);}
      else detail.innerHTML="<h3>所持品なし</h3><p>探索で手に入れた品がここに並びます。</p>";
    }
    groups.forEach((title,n)=>{
      const b=document.createElement("button");b.type="button";b.textContent=title;
      b.disabled=!!n&&!rows.some(x=>group(x)===n);b.onclick=()=>filter(n);filters.append(b);
    });
    bag.append(filters,grid);
    if(back){back.className="nocturne-return";bag.append(back);}
    list.replaceChildren(bag,detail);
    filter(filters.children[category].disabled?0:category,dlg.open&&tab===0);
    crown.lastElementChild.textContent="所持数　"+$("field-inventory-count").textContent;
  }
  dlg.addEventListener("keydown",e=>{
    if(!active()||e.target.matches("select,input,textarea")||e.altKey||e.metaKey||e.ctrlKey)return;
    if(["ArrowLeft","ArrowRight"].includes(e.key)){
      e.preventDefault();e.stopPropagation();
      const next=tabs[(tab+tabs.length+(e.key==="ArrowLeft"?-1:1))%tabs.length];
      next.click();next.focus({preventScroll:true});
    }
  });
  return {open,change,sync,pack};
})();

/* One short trace follows the player's focus. Ink remains legible while the glint travels. */
;(() => {
  let trace=null;
  const selector=[
    '#field-inventory-dialog button','#stage-select-dialog .field-floor-button',
    '#kotama-choice-dialog button','#field-dialog button','#save-dialog button','#load-dialog button',
    '#battle-commands button','#field-inventory-open','#exp-clue','#field-map-rail button',
    '#home .main-nav button','.facility-scene-menu button'
  ].join(",");
  const clear=()=>{trace?.remove();trace=null;};
  const ns="http://www.w3.org/2000/svg";
  function draw(e){
    if(e.pointerType==="touch" || !document.body.hasAttribute("data-city-motion"))return;
    const target=e.target.closest?.(selector);
    if(!target||target.disabled||(e.relatedTarget instanceof Node&&target.contains(e.relatedTarget))||target.getAttribute("aria-disabled")==="true")return;
    if(e.type==="focusin"&&!target.matches(":focus-visible"))return;
    if(target.matches("[data-item-detail]")&&e.type==="focusin"&&document.activeElement===target&&!e.relatedTarget)return;
    const el=target.matches("#field-inventory-dialog>nav button")?target.querySelector("svg")||target:target;
    const box=el.getBoundingClientRect();
    if(box.width<22||box.height<18||box.width>innerWidth*.85)return;
    const {width:w,height:h}=box, mid=w/2;
    const circle=target.hasAttribute("data-face")||target.matches(".training-ref-node")||el!==target;
    const d=circle?"M"+mid+" 0a"+mid+" "+h/2+" 0 1 1 0 "+h+"a"+mid+" "+h/2+" 0 1 1 0 -"+h:
      "M"+mid+" 0H"+(w-4)+"L"+w+" 4V"+(h-4)+"L"+(w-4)+" "+h+"H4L0 "+(h-4)+"V4L4 0Z";
    const svg=document.createElementNS(ns,"svg");
    svg.setAttribute("aria-hidden","true");
    svg.style.cssText="position:fixed;pointer-events:none;overflow:visible;z-index:2147483646;left:"+box.left+"px;top:"+box.top+"px;width:"+w+"px;height:"+h+"px;filter:drop-shadow(0 0 4px #ffc865)";
    const path=document.createElementNS(ns,"path");
    for(const [key,value] of Object.entries({d,fill:"none",stroke:"#ffeab1","stroke-width":1.5,"stroke-linecap":"round",pathLength:100}))path.setAttribute(key,value);
    svg.append(path);
    clear();trace=svg;
    (target.closest("dialog[open]")||document.body).append(svg);
    const duration=circle?410:510;
    path.animate([{strokeDasharray:"0 100"},{strokeDasharray:"100 100"}],{duration,fill:"forwards"});
    for(const [delay,radius] of [[0,2.8],[26,1.65],[51,1.12]]){
      const star=document.createElementNS(ns,"circle");
      star.setAttribute("r",radius);
      star.setAttribute("fill","#fffbda");
      star.style.offsetPath='path("'+d+'")';star.style.offsetAnchor="center";
      svg.append(star);
      star.animate([{offsetDistance:"0%"},{offsetDistance:"100%"}],{duration,delay,fill:"both"});
    }
    svg.animate([{opacity:.4},{opacity:1,offset:.2},{opacity:.92,offset:.72},{opacity:0}],duration+215)
      .onfinish=()=>{if(trace===svg)clear();};
  }
  document.addEventListener("pointerover",draw);
  document.addEventListener("focusin",draw);
  document.addEventListener("scroll",clear,true);
  document.addEventListener("click",clear,true);
  window.addEventListener("resize",clear);
})();
