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
  const moving=new WeakMap();
  const animate=(el,frames,time=390,delay=0,easing="cubic-bezier(.18,.78,.22,1)")=>{
    if(!el?.animate||!motion())return;
    moving.get(el)?.cancel();
    const a=el.animate(frames,{duration:time,delay,easing,fill:"backwards"});
    moving.set(el,a);
    a.onfinish=a.oncancel=()=>{if(moving.get(el)===a)moving.delete(el);};
  };
  const reveal=el=>animate(el,[{translate:"0 10px",opacity:.42},{translate:"0 0",opacity:1}],310);

  // One flight at a time. The cursor and all controls stay live throughout.
  let flight;
  function stopFlight(){flight?.remove();flight=null;}
  function routeLight(from,to,kind){
    stopFlight();
    if(!motion()||!active()||!from||!to||from===to||innerWidth<750)return;
    const a=from.getBoundingClientRect(),b=to.getBoundingClientRect(),o=dlg.getBoundingClientRect();
    if(!a.width||!b.width||a.bottom<0||a.top>innerHeight||b.bottom<0||b.top>innerHeight)return;
    const sx=a.left+a.width/2-o.left,sy=a.top+a.height/2-o.top;
    const x=b.left+b.width/2-o.left,y=b.top+b.height/2-o.top;
    const rail=kind==="tab",duration=rail?340:420;
    const cx=(sx+x)*.5-(rail?Math.min(28,Math.abs(sy-y)*.095):0);
    const cy=(sy+y)*.5-(rail?0:Math.min(77,Math.abs(sx-x)*.14));
    const layer=document.createElement("div");
    layer.className="ledger-flight";layer.setAttribute("aria-hidden","true");
    flight=layer;dlg.append(layer);
    const d="M"+sx+" "+sy+"Q"+cx+" "+cy+" "+x+" "+y;
    for(let n=0;n<7;n++){
      const bead=document.createElement("i");
      bead.style.offsetPath='path("'+d+'")';
      bead.style.offsetAnchor="center";
      bead.style.width=bead.style.height=(n===0?6:Math.max(1.15,3.5-n*.4))+"px";
      layer.append(bead);
      bead.animate([{offsetDistance:"0%",opacity:0},{opacity:1-n*.1,offset:.16},{opacity:.87-n*.1,offset:.8},{offsetDistance:"100%",opacity:0}],
        {duration:duration-60,delay:n*12,fill:"both",easing:"cubic-bezier(.35,0,.22,1)"});
    }
    for(let n=0;n<2;n++){
      const wave=document.createElement("b");
      layer.append(wave);
      const size=Math.min(290,b.width*(rail?1.6:1.05));
      Object.assign(wave.style,{width:size+"px",height:size+"px",left:x+"px",top:y+"px"});
      wave.animate([{transform:"translate(-50%,-50%) scale(.24)",opacity:0},{opacity:.86,offset:.2},
        {transform:"translate(-50%,-50%) scale("+(1.13+n*.22)+")",opacity:0}],
        {duration:410,delay:duration-130+n*72,fill:"both",easing:"ease-out"}).onfinish=()=>{
          if(n===1&&flight===layer)stopFlight();
        };
    }
  }
  dlg.addEventListener("scroll",stopFlight,true);
  window.addEventListener("resize",stopFlight);
  function pageTurn(prev,next){
    stopFlight();
    if(!motion())return;
    const dir=prev<0?0:Math.sign(next-prev);
    const seal=tabs[next].querySelector("svg");
    routeLight(tabs[prev]?.querySelector("svg"),seal,"tab");
    animate(seal,[{rotate:(dir*-65)+"deg",filter:"brightness(1.8)"},{rotate:"0deg",filter:"brightness(1)"}],430);
    animate(crown.firstElementChild,[{opacity:.5,translate:"0 "+(dir*13)+"px"},{opacity:1,translate:"0 0"}],300);
    // Keep the hit areas stationary. Text and illustrations arrive separately.
    const rows=list.querySelectorAll(".field-formation-slots button img,.field-audio-settings>*,.nocturne-purpose>*");
    [...rows].slice(0,8).forEach((el,i)=>animate(el,[{translate:"0 14px",opacity:.5},{translate:"0 0",opacity:1}],340,i*31));
    if(next===4){
      const tree=list.querySelector(".training-ref-tree");
      animate(tree?.querySelector("svg"),[{scale:".84",rotate:"-9deg",opacity:.4},{scale:"1",rotate:"0deg",opacity:1}],580);
      [...list.querySelectorAll(".training-ref-node")].slice(0,18).forEach((el,i)=>{
        animate(el.firstElementChild,[{scale:".7",filter:"brightness(1.8)"},{scale:"1",filter:"brightness(1)"}],380,i*16);
      });
    }
    if(next===5)animate(list.querySelector(".nocturne-journal h3"),[{opacity:.4,letterSpacing:".28em"},{opacity:1,letterSpacing:".13em"}],425);
    if(next!==0&&next!==2&&next!==1)animate(list,[{opacity:.68},{opacity:1}],190);
  }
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
    for(const b of tabs)b.dataset.expeditionCue="page";
    $("field-return-to-exploration").dataset.expeditionCue="back";
    dlg.setAttribute("aria-label","探索メニュー");
    tabs.forEach((b,i)=>{b.insertAdjacentHTML("afterbegin",emblem(i));b.title=b.textContent;});
    faces.innerHTML=getParty().map(c=>'<button type="button" aria-label="'+esc(c.name)+'" title="'+esc(c.name)+'" data-face="'+esc(c.id)+'"><span>'+getCharacterImage(c)+'</span></button>').join("");
    for(const b of faces.children)b.onclick=()=>choose(b.dataset.face);
    change();
    tabs[tab]?.focus({preventScroll:true});
    animate(crown,[{opacity:0,translate:"0 -8px"},{opacity:1,translate:"0 0"}]);
    [...faces.children].forEach((b,i)=>animate(b,[{scale:".7",opacity:0},{scale:"1",opacity:1}],360,i*40));
    dlg.addEventListener("close",()=>{
      lastShown="";stopFlight();crown.remove();
      for(const b of tabs)delete b.dataset.expeditionCue;
      delete $("field-return-to-exploration").dataset.expeditionCue;dlg.removeAttribute("aria-label");
      tabs.forEach(b=>{b.querySelector("svg")?.remove();b.removeAttribute("title");});
      tab=-1;category=0;selected=previousHero="";vitalSigns=null;
    },{once:true});
  }
  function capacity(){
    const label=crown.lastElementChild;
    label.textContent="所持数　"+$("field-inventory-count").textContent;
    const [count,limit]=label.textContent.match(/[0-9]+/g)||[];
    if(!Number(limit))return;
    const bar=document.createElement("i");
    bar.className="pack-weight";
    bar.style.setProperty("--used",Math.min(1,count/limit));
    if(count/limit>=.9)bar.classList.add("almost-full");
    label.append(bar);
    animate(bar,[{clipPath:"inset(0 100% 0 0)"},{clipPath:"inset(0 0% 0 0)"}],490);
  }
  function change(){
    if(!active())return;
    const prev=tab;
    tab=tabs.findIndex(b=>b.id===dlg.dataset.menuTab);
    crown.firstElementChild.innerHTML=emblem(tab)+'<b><small>'+names[tab]+'</small>'+esc(tabs[tab].textContent)+'</b>';
    if(tab===0)capacity();
    else crown.lastElementChild.textContent=fieldFloorLabel(fieldState.area,fieldState.floor);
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
    if(prev!==tab)pageTurn(prev,tab);
  }
  let previousHero="",lastShown="";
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
      const delta=[...faces.children].findIndex(b=>b.dataset.face===id)-[...faces.children].findIndex(b=>b.dataset.face===lastShown);
      lastShown=id;
      const art=list.querySelector(".field-status-art img");
      animate(art,[{translate:(delta<0?"-5%":"5%")+" 0",scale:"1.075",opacity:.2},
        {opacity:1,offset:.54},{translate:"0 0",scale:"1",opacity:1}],535);
      animate(level,[{rotate:"-22deg",scale:".76"},{rotate:"0deg",scale:"1"}],530,65);
      animate(list.querySelector(".field-status-art-caption"),[{translate:"0 18px",opacity:.1},{translate:"0 0",opacity:1}],390,105);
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
  // A modal reader, independent of the field dialogue and its completion handlers.
  function reread(record, trigger){
    const echo=window.KotamaTrail.recall(record.floor,record.phase);
    if(!echo||!active())return;
    const reader=document.createElement("dialog");
    reader.className="bell-reader";
    reader.setAttribute("aria-labelledby","bell-heading");
    reader.innerHTML=`<header><small>帰り鈴　／　${record.floor} F</small><h3 id="bell-heading">${esc(record.title)}</h3><button type="button" aria-label="記録を閉じる">×</button></header>
      <div class="bell-leaf"><figure aria-hidden="true"><svg viewBox="0 0 180 180" fill="none" stroke="currentColor">
      <circle cx="90" cy="90" r="80" opacity=".38"/><circle cx="90" cy="90" r="73" stroke-width="3" stroke-dasharray="1 6"/>
      <path d="M90 1l4 9-4 9-4-9Zm0 160 4 9-4 9-4-9ZM1 90l9-4 9 4-9 4zm160 0 9-4 9 4-9 4Z" fill="currentColor"/>
      <g stroke-width="1.8"><circle cx="90" cy="49" r="7"/><path d="M86 54Q65 58 64 85Q63 103 53 109L53 114Q90 126 127 114L127 109Q117 103 116 85Q115 58 94 54ZM70 84Q71 67 82 64M54 109Q90 119 126 109M81 120a9 9 0 0 0 18 0M90 73l4 12 8 4-8 4-4 12-4-12-8-4 8-4Z"/></g></svg><div></div></figure>
      <section aria-live="polite" aria-atomic="true"><strong></strong><p></p></section></div>
      <footer><button type="button">‹　前へ</button><span></span><button type="button" autofocus>次へ　›</button></footer>`;
    const [close,back,next]=reader.querySelectorAll("button");
    const art=reader.querySelector("figure div"), bell=reader.querySelector("svg"), leaf=reader.querySelector("section");
    const progress=reader.querySelector("footer span");
    let page=0;
    function show(i){
      if(i<0)return;
      if(i>=echo.lines.length){reader.close();return;}
      const step=i>=page?1:-1;
      page=i;
      const line=echo.lines[i], speaker=getCharacter(line.who);
      leaf.firstElementChild.textContent=speaker?.name||(line.who==="answer"?"選んだ答え":echo.saved?"旅の記憶":"今の仲間と振り返る");
      leaf.lastElementChild.textContent=line.text;
      art.innerHTML=speaker?getCharacterImage(speaker):"";
      bell.style.opacity=speaker?".19":"1";
      progress.innerHTML=echo.lines.map((_,j)=>'<i class="'+(j===i?"present":j<i?"past":"")+'"></i>').join("");
      progress.setAttribute("aria-label",(i+1)+" / "+echo.lines.length);
      back.disabled=!i;
      next.textContent=i===echo.lines.length-1?"一覧へ　›":"次へ　›";
      if(!i&&document.activeElement===back)next.focus();
      animate(leaf,[{opacity:.35,translate:step*12+"px 0"},{opacity:1,translate:"0 0"}],310);
      if(speaker)animate(art,[{opacity:.12,translate:"-8% 0",scale:".92"},{opacity:1,translate:"0 0",scale:"1"}],490);
      else animate(bell.querySelector("g"),[{rotate:"-17deg"},{rotate:"11deg"},{rotate:"-6deg"},{rotate:"0deg"}],840);
      animate(progress.querySelector(".present"),[{scale:"2.2",opacity:.2},{scale:"1",opacity:1}],390);
    }
    function keys(e){
      if(!reader.open)return;
      e.stopImmediatePropagation();
      const op={ArrowRight:next,ArrowLeft:back,Escape:close}[e.key];
      if(op){e.preventDefault();if(!e.repeat)op.click();}
    }
    close.onclick=()=>reader.close();
    back.onclick=()=>show(page-1);
    next.onclick=()=>show(page+1);
    const dismiss=()=>reader.close();
    dlg.addEventListener("close",dismiss);
    window.addEventListener("keydown",keys,true);
    reader.onclose=()=>{
      window.removeEventListener("keydown",keys,true);
      dlg.removeEventListener("close",dismiss);
      reader.remove();
      if(active()&&trigger.isConnected)trigger.focus({preventScroll:true});
    };
    document.body.append(reader);
    reader.showModal();
    show(0);
    animate(reader,[{opacity:.4,scale:".94"},{opacity:1,scale:"1"}],340);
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
    right.querySelectorAll("article").forEach((row,i)=>{
      const read=document.createElement("button");
      read.type="button";
      read.setAttribute("aria-label",pageOrder[i].title+"を読み返す");
      read.setAttribute("aria-haspopup","dialog");
      read.textContent="読み返す　›";
      read.onclick=()=>reread(pageOrder[i],read);
      row.append(read);
    });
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
    function select(i,focus,fly=false){
      const x=rows[i];selected=key(x);
      items.forEach((item,j)=>item.setAttribute("aria-pressed",String(i===j)));
      detail.innerHTML='<figure></figure><small>'+groups[group(x)]+'　／　所持数 '+x.n+'</small><h3>'+esc(x.name)+'</h3><p>'+esc(x.item?.description||x.item?.effect||(group(x)===3?"迷宮で得た素材。街の商店で売却できます。":"所持アイテム"))+'</p>';
      const figure=detail.firstElementChild;figure.append(art(x));
      if(x.item?.effect&&x.item.effect!==x.item.description)detail.insertAdjacentHTML("beforeend","<strong>"+esc(x.item.effect)+"</strong>");
      const button=discard[i];
      button.setAttribute("aria-label",x.name+"を1個捨てる");
      detail.append(button);detail.scrollTop=0;
      animate(figure.firstChild,[{scale:".73",rotate:"-9deg",opacity:.2},{scale:"1.04",offset:.67,opacity:1},{scale:"1",rotate:"0deg",opacity:1}],450);
      if(fly){
        routeLight(items[i],figure,"item");
        animate(detail.querySelector("h3"),[{translate:"0 7px",opacity:.68},{translate:"0 0",opacity:1}],230);
      }
      if(focus)items[i].focus({preventScroll:true});
    }
    items.forEach((button,i)=>{
      button.replaceChildren(art(rows[i]),document.createElement("span"),document.createElement("b"));
      button.children[1].textContent=rows[i].name;
      button.children[2].textContent="× "+rows[i].n;
      button.dataset.expeditionCue=group(rows[i])===1?"gear":"trinket";
      button.onclick=()=>select(i,false,true);grid.append(button);
    });
    // Arrow movement follows the actual column count, including narrow layouts
    // and partially filled rows. The discard action never takes focus here.
    grid.addEventListener("keydown",event=>{
      if(event.altKey||event.metaKey||event.ctrlKey||!event.key.startsWith("Arrow"))return;
      const visible=items.filter(b=>!b.hidden);
      const index=visible.indexOf(event.target);
      if(index<0)return;
      const cols=new Set(visible.map(b=>b.offsetLeft)).size;
      const offset={ArrowLeft:-1,ArrowRight:1,ArrowUp:-cols,ArrowDown:cols}[event.key];
      const to=visible[index+offset];
      event.preventDefault();event.stopPropagation();
      if(!to)return;
      to.scrollIntoView({block:"nearest",inline:"nearest"});
      select(items.indexOf(to),true,true);
    });
    const filters=document.createElement("section");filters.className="nocturne-filters";
    function filter(n,focus){
      stopFlight();
      const oldPlaces=new Map();
      if(motion()&&grid.isConnected&&category!==n){
        for(const b of items)if(!b.hidden)oldPlaces.set(b,b.getBoundingClientRect());
      }
      category=n;
      [...filters.children].forEach((b,i)=>b.setAttribute("aria-pressed",String(i===n)));
      let rank=0;
      items.forEach((b,i)=>{
        b.hidden=!!n&&group(rows[i])!==n;
        moving.get(b)?.cancel();
      });
      const idx=items.findIndex((b,i)=>!b.hidden&&key(rows[i])===selected);
      const first=idx>=0?idx:items.findIndex(b=>!b.hidden);
      if(first>=0){select(first,focus);grid.scrollTop=Math.max(0,items[first].offsetTop-grid.clientHeight+items[first].offsetHeight);}
      else detail.innerHTML="<h3>所持品なし</h3><p>探索で手に入れた品がここに並びます。</p>";
      if(!motion())return;
      for(const b of items){
        if(b.hidden||rank>=12)continue;
        const prev=oldPlaces.get(b),r=b.getBoundingClientRect();
        const start=prev?{translate:(prev.left-r.left)+"px "+(prev.top-r.top)+"px",opacity:.8}:{translate:"0 9px",opacity:.12};
        animate(b,[start,{translate:"0 0",opacity:1}],prev?410:270,prev?0:rank*22,prev?"cubic-bezier(.32,.18,.26,1)":undefined);
        rank++;
      }
    }
    groups.forEach((title,n)=>{
      const b=document.createElement("button");b.type="button";b.textContent=title;b.dataset.expeditionCue="page";
      b.disabled=!!n&&!rows.some(x=>group(x)===n);b.onclick=()=>filter(n);filters.append(b);
    });
    bag.append(filters,grid);
    if(back){back.className="nocturne-return";bag.append(back);}
    list.replaceChildren(bag,detail);
    filter(filters.children[category].disabled?0:category,dlg.open&&tab===0);
    if(tab===0)capacity();
  }
  // Capture the old slots before the game redraws them. Each figure travels
  // along its own arc, while the new slots remain immediately selectable.
  const slotSelector="[data-field-slot]";
  const slots=()=>[...list.querySelectorAll(slotSelector)];
  dlg.addEventListener("click",e=>{
    const slot=e.target.closest(slotSelector);
    if(!active()||tab!==3||!slot||slot.disabled)return;
    const before=slots(), at=before.indexOf(slot);
    const from=before.findIndex(el=>el.matches('[aria-pressed=true]'));
    const old=before.map(el=>el.querySelector(".field-formation-art").getBoundingClientRect());
    const scroll=list.scrollTop;
    slot.addEventListener("click",()=>{
      if(!active()||tab!==3||slot.isConnected)return;
      const board=list.querySelector(".field-formation-board");
      if(!board)return;
      const now=slots(), destination=now[at];
      list.scrollTop=scroll;
      destination.focus({preventScroll:true});
      const help=board.querySelector("p");
      help.setAttribute("role","status");
      if(destination.getAttribute("aria-pressed")==="true"){
        help.textContent=destination.querySelector("strong").textContent+" の移動先を選択　／　もう一度選ぶと解除";
        return;
      }
      if(from<0||from===at)return;
      const name=destination.querySelector("strong").textContent;
      const label=(destination.dataset.fieldRow==="front"?"前衛":"後衛")+" "+(Number(destination.dataset.fieldSlot)+1);
      help.textContent=name+" を"+label+" に配置しました";
      for(const [i,j] of [[at,from],[from,at]]){
        const tile=now[i], art=tile.querySelector(".field-formation-art");
        if(art.classList.contains("field-formation-empty"))continue;
        const rect=art.getBoundingClientRect();
        const dx=old[j].left-rect.left,dy=old[j].top-rect.top;
        const length=Math.hypot(dx,dy)||1, bend=Math.min(rect.height*.38,length*.3);
        tile.classList.add("ledger-land");
        tile.style.zIndex=i===at?"4":"3";
        animate(art,[
          {translate:dx+"px "+dy+"px",scale:"1"},
          {translate:(dx*.5+dy*bend/length)+"px "+(dy*.5-dx*bend/length)+"px",scale:".87",offset:.42},
          {translate:"0 0",scale:"1.045",offset:.84},{translate:"0 0",scale:"1"}
        ],590,0,"cubic-bezier(.32,.1,.26,1)");
        animate(tile.querySelector("strong"),[{opacity:.2,translate:"0 6px"},{opacity:1,translate:"0 0"}],230,135);
      }
    },{once:true});
  },true);
  dlg.addEventListener("keydown",e=>{
    if(!active()||e.target.matches("select,input,textarea")||e.altKey||e.metaKey||e.ctrlKey)return;
    if(e.target.matches(slotSelector)&&e.key.startsWith("Arrow")){
      const grid=slots(),i=grid.indexOf(e.target);
      const j={ArrowLeft:i-1,ArrowRight:i+1,ArrowDown:i+3,ArrowUp:i-3}[e.key];
      e.preventDefault();e.stopPropagation();
      grid[j]?.focus();
      return;
    }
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
      // Reuse the border path. A separate offset-path on an SVG circle
      // inherits a viewport-based anchor and drifts away from the stroke.
      const star=path.cloneNode(false);
      star.setAttribute("stroke-width",2*radius);
      star.setAttribute("stroke","#fffbda");
      star.setAttribute("stroke-dasharray",".01 100");
      svg.append(star);
      star.animate([{strokeDashoffset:"0"},{strokeDashoffset:"-99.99"}],{duration,delay,fill:"both"});
    }
    svg.animate([{opacity:.4},{opacity:1,offset:.2},{opacity:.92,offset:.72},{opacity:0}],duration+215)
      .onfinish=()=>{if(trace===svg)clear();};
  }
  // Confirm at the point of input. Keep a single short-lived burst on the
  // dialog, independent of the selected slot being replaced on this click.
  let echo;
  function dismiss(){echo?.remove();echo=null}
  function confirmSelection(e){
    const button=e.target.closest?.(selector);
    if(!button||button.disabled||button.matches('[aria-disabled=true],#battle-commands button'))return;
    if(!document.body.hasAttribute("data-city-motion")||document.hidden)return;
    const box=button.getBoundingClientRect();
    if(!box.width||!box.height)return;
    dismiss();
    const x=e.detail?e.clientX:box.left+box.width/2;
    const y=e.detail?e.clientY:box.top+box.height/2;
    const node=echo=document.createElementNS(ns,"svg");
    node.setAttribute("aria-hidden","true");
    node.setAttribute("viewBox","-40 -40 80 80");
    node.setAttribute("class","ledger-echo");
    node.style.cssText="position:fixed;pointer-events:none;z-index:2147483646;width:80px;height:80px;left:"+(x-40)+"px;top:"+(y-40)+"px";
    (button.closest("dialog[open]")||document.body).append(node);
    for(const [r,dash,angle] of [[26,"98 13 40 13",54],[32,"2 23 2 23.25",-38]]){
      const ring=document.createElementNS(ns,"circle");
      for(const [key,val] of Object.entries({r,fill:"none",stroke:"#ffedb5","stroke-width":r===26?1.3:3,"stroke-linecap":"round","stroke-dasharray":dash}))ring.setAttribute(key,val);
      node.append(ring);
      ring.animate([{transform:"scale(.18)"},{transform:"rotate("+angle+"deg) scale(1)"}],{duration:370,easing:"cubic-bezier(.17,.8,.21,1)",fill:"both"});
    }
    node.animate([{opacity:.4},{opacity:1,offset:.18},{opacity:0}],380).onfinish=()=>{if(echo===node)dismiss()};
  }
  document.addEventListener("click",confirmSelection,true);
  document.addEventListener("close",dismiss,true);
  document.addEventListener("scroll",dismiss,true);
  window.addEventListener("resize",dismiss);
  document.addEventListener("pointerover",draw);
  document.addEventListener("focusin",draw);
  document.addEventListener("scroll",clear,true);
  document.addEventListener("click",clear,true);
  document.addEventListener("close",clear,true);
  document.addEventListener("pointerout",e=>{
    const el=e.target.closest?.(selector);
    if(el&&!(e.relatedTarget instanceof Node&&el.contains(e.relatedTarget)))clear();
  });
  window.addEventListener("resize",clear);
})();
