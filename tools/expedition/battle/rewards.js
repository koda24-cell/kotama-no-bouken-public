// PC victory presentation. Consume the saved award snapshot, never grant a reward here.
(()=>{
  "use strict";
  const desktop=()=>matchMedia("(min-width:900px) and (orientation:landscape)").matches;
  function motion(el,frames,duration,delay=0){
    if(reducedCityMotion()||!el?.animate)return;
    return el.animate(frames,{duration:battleDelayMs(duration),delay:battleDelayMs(delay),
      easing:"cubic-bezier(.2,.69,.19,1)",fill:"backwards"});
  }
  function reveal(el,delay=0,x=28){
    motion(el,[{opacity:0,transform:"translateX("+x+"px)"},{opacity:1,transform:"none"}],445,delay);
  }
  function glint(el){
    motion(el,[{opacity:0,transform:"translateX(-110%)"},{opacity:1,offset:.32},{opacity:0,transform:"translateX(115%)"}],680);
  }
  function artwork(id){
    return window.KotamaShopArt?.forLedger?.(id) || document.createTextNode("◇");
  }
  function merge(entries){
    const byId=new Map();
    for(const entry of entries){
      const key=entry.id||entry.name;
      if(byId.has(key))byId.get(key).count+=entry.count;
      else byId.set(key,{...entry});
    }
    return [...byId.values()];
  }
  function treasure(el,item){
    el.innerHTML='<span class="laurel-gem"></span><strong>'+esc(item.name)+'</strong><b>×'+item.count+'</b><i class="laurel-light"></i>';
    el.firstChild.append(artwork(item.id));
  }
  function illuminate(el,i){
    reveal(el,i*85);
    motion(el.firstChild,[{opacity:0,transform:"scale(.52) rotate(-24deg)"},{opacity:1,transform:"scale(1.13)",offset:.62},{transform:"none"}],560,i*85);
    glint(el.lastChild);
  }
  // Field narration still owns input and dismissal. Empty/exhausted sources have no reveal.
  function discovery({detail:d}){
    if(!desktop()||state.screen!=="field")return;
    const {items=[],materials=[],gold=0}=d.granted||{materials:d.material&&d.count>0?[[d.material,d.count]]:[]};
    if(!items.length&&!materials.length&&!gold)return;
    const ribbon=document.createElement("div");
    ribbon.className="laurel-find";
    ribbon.toggleAttribute("data-still",reducedCityMotion());
    ribbon.setAttribute("aria-hidden","true");
    ribbon.innerHTML='<div>獲得品</div>';
    for(const [id,count] of [...items,...materials]){
      const slot=document.createElement("span");
      treasure(slot,{id,count,name:items.some(v=>v[0]===id)?fieldItemName(id):fieldMaterialName(id)});
      ribbon.append(slot);
    }
    if(gold)ribbon.insertAdjacentHTML("beforeend",'<strong>＋ '+gold+' G</strong>');
    $("field").append(ribbon);
    document.addEventListener("field:dialog:close",()=>ribbon.remove(),{once:true});
    motion(ribbon,[{opacity:0,transform:"translateY(18px)"},{opacity:1,transform:"none"}],340);
    ribbon.querySelectorAll(":scope>span").forEach(illuminate);
  }
  for(const name of ["chest","puzzle:reward","gather"])document.addEventListener("field:"+name,discovery);

  function victory(rows,items){
    const hero=rows.findIndex(m=>m.to>m.from);
    const first=hero>=0?hero:Math.max(0,rows.findIndex(m=>!m.ko));
    const exchange=selectVictoryLevelUpExchange(rows,id=>getCharacter(id)?.personality);
    const rank=battleState.encounterMode?null:battleState.rankResult;
    const title=$("result-title").textContent.replace(/[!！]$/,"");
    const summary=$("result-message").textContent.split("\n").filter(line=>line&&!line.startsWith("経験値")&&!line.includes("（スキルポイント獲得）"));
    const normal=summary[0]?.includes("を倒した！");
    const heading=normal?summary.shift().split("を倒した！")[0]:(battleState.enemy?.name||"戦闘勝利");
    const stats=summary.findIndex(line=>line.includes("ターン ／ 戦闘不能"));
    if(stats!==-1)summary.splice(stats,1);
    const turn=rank?.turns??Math.max(1,battleState.turnCount+1);
    const next=$("next-stage-button");
    const label=next&&!next.hidden?next.textContent:"ホームへ戻る";
    const portrait=m=>getCharacterImage(getCharacter(m.id));
    const screen=document.createElement("dialog");
    screen.id="victory-screen";
    screen.className="laurels";
    screen.toggleAttribute("data-still",reducedCityMotion());
    screen.tabIndex=-1;
    screen.setAttribute("aria-labelledby","victory-heading");
    screen.innerHTML=`
      <div class="laurel-stage">
        <header><small>✦　BATTLE RESULT　✦</small><h1 id="victory-heading">${esc(title)}</h1></header>
        <section class="laurel-focus" aria-live="polite">
          <div class="laurel-wheel"><i class="laurel-orbit"></i></div><div class="laurel-art"></div>
          <div class="laurel-caption"></div>
        </section>
        <main>
          <div class="laurel-stats">
            ${rank?'<div class="laurel-rank"><small>RANK</small>'+esc(rank.rank)+'</div>':''}
            <div><strong>${esc(heading)}</strong><small>${turn} ターン　／　戦闘不能 ${rank?.kos??battleState.koCount??0} 人</small></div>
            <div><strong>＋${battleState.lastRewardGold} G</strong>${rank?'<small>ランク報酬 ＋'+rank.bonus+' G</small>':''}</div>
          </div>
          <h2>獲得経験値 <small>EXPERIENCE</small></h2>
          ${rows.map((m,i)=>`<button class="laurel-ally${m.ko?' fallen':''}" data-xp-index="${i}">
            <span class="laurel-face" data-face="${esc(m.id)}">${portrait(m)}</span>
            <span class="laurel-label"><strong>${esc(m.name)}</strong><span></span></span>
            <span class="laurel-exp"><span></span><i><b></b></i></span>
            <span class="laurel-up"><b hidden>LEVEL UP</b><span></span></span><i class="laurel-light"></i></button>`).join("")}
          <h2>獲得アイテム <small>TREASURE</small></h2>
          <div class="laurel-drops">${items.length?"":"ドロップアイテムなし"}</div>
          <div class="laurel-notes">${esc(summary.join("\n"))}</div>
          <footer><small>仲間や獲得品を選択して詳細を表示</small><button class="victory-primary">演出を送る</button></footer>
        </main>
      </div>`;
    const find=q=>screen.querySelector(q);
    const art=find(".laurel-art"),cap=find(".laurel-caption"),primary=find(".victory-primary");
    const cards=[...screen.querySelectorAll(".laurel-ally")];
    const loot=items.map(item=>{
      const slot=document.createElement("button");
      slot.className="victory-loot";
      treasure(slot,item);
      find(".laurel-drops").append(slot);
      return slot;
    });
    const remarks=(exchange?.lines||[]).map(line=>{
      const p=document.createElement("p");
      p.innerHTML='<b>'+esc(line.name)+'</b>　'+esc(line.text);
      p.style.visibility="hidden";
      find(".laurel-notes").append(p);
      return p;
    });
    const gauges=cards.map(el=>({
      level:el.querySelector(".laurel-label span"),count:el.querySelector(".laurel-exp span"),
      meter:el.querySelector(".laurel-exp b"),badge:el.querySelector(".laurel-up b"),gain:el.querySelector(".laurel-up span")
    }));
    const levels=rows.map(m=>m.from);
    let current=-1,ready=false,leaving=false,unlock=0;
    function caption(i){
      const m=rows[i],lv=levels[i],up=lv-m.from;
      cap.innerHTML=`<small>${up?"LEVEL UP":m.ko?"戦闘不能":"PARTY MEMBER"}</small>
        <strong>${esc(m.name)}</strong> <span>Lv.${m.from}${up?'　→　<b>'+lv+'</b>':''}</span>
        <div>${up?'スキルポイント　＋'+up*LEVEL_SKILL_POINTS:m.ko?'経験値の獲得なし':m.from>=LEVEL_CAP?'上限到達':'獲得経験値　＋'+m.gained}</div>`;
    }
    function select(i){
      if(i<0||current===i)return;
      current=i;
      [...cards,...loot].forEach((card,n)=>card.setAttribute("aria-pressed",String(i===n)));
      const item=items[i-rows.length];
      art.classList.toggle("is-item",!!item);
      if(item){
        art.replaceChildren(artwork(item.id));
        const total=materials[item.id]??inventory[item.id];
        cap.innerHTML='<small>ITEM GET</small><strong>'+esc(item.name)+'</strong> <span>× '+item.count+'</span><div>'+
          (total==null?"獲得アイテム":"所持数　"+total)+'</div>';
      }else{
        art.innerHTML=portrait(rows[i]);
        art.dataset.face=rows[i].id;
        caption(i);
      }
      reveal(art,0,-34);
      reveal(cap,65,-14);
    }
    function rise(el,i){
      glint(el.lastChild);
      motion(gauges[i].meter.parentNode,[{background:"#fff2b0",boxShadow:"0 0 13px #ffe8a8"},{background:"#050710",boxShadow:"none"}],490);
      motion(el.querySelector(".laurel-up"),[{opacity:0,transform:"scale(1.42)"},{opacity:1,transform:"scale(.94)",offset:.55},{transform:"none"}],450);
      if(i!==current)return;
      motion(cap,[{transform:"translateY(14px)",opacity:.3},{transform:"none",opacity:1}],350);
      motion(find(".laurel-wheel"),[{filter:"brightness(2.8)",transform:"scale(.87)"},{filter:"none",transform:"none"}],710);
      for(let k=0;k<14;k++){
        const spark=document.createElement("i");
        spark.className="laurel-spark";
        spark.style.left=(9+k*37%82)+"%";
        spark.style.top=(55+k*13%40)+"%";
        art.append(spark);
        const a=motion(spark,[{opacity:0,transform:"translateY(0) scale(.4)"},{opacity:1,offset:.22},{opacity:0,transform:"translateY(-26vh) rotate(100deg)"}],700+k%4*80,k%5*38);
        if(a)a.onfinish=()=>spark.remove();else spark.remove();
      }
    }
    function paint(m,i,t,animate){
      const el=cards[i];
      let lv=m.from,cur=m.before+Math.floor(m.gained*t);
      while(lv<m.to&&cur>=levelExpToNext(lv)){cur-=levelExpToNext(lv);lv++}
      if(t===1){lv=m.to;cur=m.after}
      const cap=lv>=LEVEL_CAP,need=levelExpToNext(lv);
      const changed=levels[i]!==lv;
      levels[i]=lv;
      const up=lv>m.from;
      const g=gauges[i];
      if(t<1&&g.last===cur&&!changed)return;
      g.last=cur;
      el.classList.toggle("growing",up);
      g.level.textContent="Lv."+m.from+(up?" → "+lv:"");
      g.count.textContent=cap?"MAX":cur+" / "+need;
      g.meter.toggleAttribute("data-empty",!cap&&cur===0);
      g.meter.style.width=(cap?100:100*cur/Math.max(1,need))+"%";
      g.badge.hidden=!up;
      g.gain.textContent=m.ko?"戦闘不能":cap&&!m.gained?"上限到達":
        '+'+Math.floor(m.gained*t)+' EXP';
      if(changed){
        if(current===i)caption(i);
        if(animate)rise(el,i);
      }
    }
    function finish(animate){
      if(ready)return;
      ready=true;
      rows.forEach((m,i)=>paint(m,i,1,false));
      [...loot,...remarks].forEach((el,i)=>{
        el.style.visibility="visible";
        if(animate)el.classList.contains("victory-loot")?illuminate(el,i):reveal(el,150+i*220);
      });
      unlock=performance.now()+(reducedCityMotion()?0:animate?battleDelayMs(380+remarks.length*220):310);
      primary.textContent=label;
      if(animate)reveal(primary,100);
    }
    function advance(){
      if(!ready){
        screen.getAnimations({subtree:true}).forEach(a=>a.cancel());
        finish(false);
        return;
      }
      if(leaving||performance.now()<unlock)return;
      leaving=true;
      screen.close();
      nextStage();
    }
    screen.addEventListener("click",e=>{
      const button=e.target.closest("button");
      if(!button||button===primary){advance();return}
      select([...cards,...loot].indexOf(button));
    });
    screen.addEventListener("keydown",e=>{
      if(!["Enter"," "].includes(e.key))return;
      e.stopPropagation();
      if(e.repeat||e.target===screen)e.preventDefault();
      if(!e.repeat&&e.target===screen)advance();
    });
    screen.addEventListener("cancel",e=>{e.preventDefault();select(first)});
    screen.addEventListener("close",()=>{
      screen.remove();
      if(!$("victory-screen"))document.body.classList.remove("victory-open");
    },{once:true});
    loot.forEach(slot=>slot.style.visibility="hidden");
    document.body.append(screen);
    document.body.classList.add("victory-open");
    screen.showModal();
    screen.focus({preventScroll:true});
    select(first);
    if(reducedCityMotion()){finish(false);return}
    motion(find(".laurel-wheel"),[{opacity:0,transform:"rotate(-46deg) scale(.63)"},{opacity:1,transform:"none"}],760);
    motion(find(".laurel-orbit"),[{transform:"rotate(-135deg)"},{transform:"rotate(62deg)"}],2350);
    motion(screen,[{opacity:0},{opacity:1}],320);
    reveal(find("header"),60,-42);
    reveal(find(".laurel-stats"),80);
    cards.forEach((el,i)=>reveal(el,120+i*60));
    const start=performance.now()+battleDelayMs(390);
    const duration=battleDelayMs(1210);
    function tick(now){
      if(!screen.open||ready)return;
      const t=(now-start)/duration;
      rows.forEach((m,i)=>paint(m,i,Math.min(1,Math.max(0,t-i*.042)),true));
      if(t>=1+(rows.length-1)*.042)finish(true);
      else requestAnimationFrame(tick);
    }
    tick(performance.now());
  }
  window.addEventListener("DOMContentLoaded",()=>{
    const original=window.showVictoryResult;
    window.showVictoryResult=function(levelResult,drops){
      const rows=levelResult?.members?.filter(m=>m.active);
      if(!desktop()||!rows?.length||battleState.hiddenBossMode||$("victory-screen"))return original(levelResult,drops);
      try{victory(rows,merge(drops||[]))}
      catch(error){
        console.warn("Victory presentation",error);
        $("victory-screen")?.remove();
        return original(levelResult,drops);
      }
    };
  });
})();
