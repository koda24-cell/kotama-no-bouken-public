  // Ephemeral conversation history. Choices never write to the save, shop or story ledger.
  const tales=__TALES__;
  const visits=new Map();
  let thread=null, currentLine="", currentName="", pendingChoices=null;
  function nextStory(id){
    const pool=tales[id];
    if(!pool)return null;
    const i=visits.get(id)||0, tale=pool[i%pool.length];
    visits.set(id,i+1);
    return [{text:tale.lead,mood:"normal"},{text:tale.prompt,options:tale.options,pose:tale.pose,mood:id==="noel"?"worried":"happy"}];
  }
  function resetConversation(){
    const d=dialog();
    d.querySelector(".talk-history").replaceChildren();
    d.querySelector(".reply-tray").replaceChildren();
    d.querySelector("[data-npc-next]").hidden=false;
    pendingChoices=null;thread=null;currentLine=currentName="";
    delete d.dataset.choosing;
    delete d.dataset.scenery;
    d.querySelector(".scene-return").hidden=true;
    lastControl=null;
    delete d.dataset.chime;
  }
  function remember(speaker=currentName,text=currentLine,mine=false){
    if(!text)return;
    const history=dialog().querySelector(".talk-history");
    const row=document.createElement("li");
    if(mine)row.classList.add("from-player");
    const who=document.createElement("strong");
    who.textContent=speaker;
    const words=document.createElement("span");
    words.textContent=text;
    row.append(who,words);history.append(row);
    followHistory=true;
    history.scrollTop=history.scrollHeight;
    if(!reducedUiEffects()){
      const offset=Math.min(row.offsetHeight+8,110);
      history.getAnimations({subtree:true}).filter(a=>a.id==="lumiere-log").forEach(a=>a.cancel());
      for(const piece of history.children){
        piece.animate([{translate:"0 "+offset+"px"},{translate:"0 0"}],
                      {id:"lumiere-log",duration:235,easing:"cubic-bezier(.2,.74,.24,1)"});
      }
    }
  }
  function choose(i){
    if(!pendingChoices||!thread||typing?.isTyping()||!dialog().open)return;
    const chosen=pendingChoices[i];
    if(!chosen)return;
    pendingChoices=null;
    const d=dialog();
    d.querySelector(".reply-tray").replaceChildren();
    delete d.dataset.choosing;
    remember();remember("コタマ",chosen[0],true);
    thread.push({text:chosen[1],mood:"happy",pose:chosen[2]});
    step++;paint();
    d.querySelector("[data-npc-next]").focus({preventScroll:true});
  }
  function offer(page,reveal){
    const d=dialog(),next=d.querySelector("[data-npc-next]");
    next.hidden=!!page?.options;
    if(!page?.options)return;
    pendingChoices=page.options;
    Promise.resolve(reveal?.done).then(()=>{
      if(!d.open||typing!==reveal||pendingChoices!==page.options||thread?.[step]!==page)return;
      const tray=d.querySelector(".reply-tray");
      tray.replaceChildren();
      pendingChoices.forEach(([label],i)=>{
        const b=document.createElement("button");b.type="button";b.dataset.answer=String(i);
        b.textContent=label;b.onclick=()=>choose(i);
        tray.append(b);
      });
      d.dataset.choosing="true";
    });
  }
  document.addEventListener("keydown",e=>{
    // Holding a key after a reply must not activate the newly focused ▼ or
    // the talk button that regains focus when the native dialog closes.
    if(e.repeat&&(e.key==="Enter"||e.code==="Space")&&(dialog()?.open||e.target.closest?.("[data-npc-talk]"))){
      e.preventDefault();e.stopImmediatePropagation();return;
    }
    if(!pendingChoices||!dialog()?.open||e.altKey||e.ctrlKey||e.metaKey)return;
    const options=[...dialog().querySelectorAll("[data-answer]")];
    if(options.length!==2)return;
    const i=options.indexOf(document.activeElement);
    let index;
    if(["ArrowDown","ArrowRight"].includes(e.key))index=(i+1)%2;
    else if(["ArrowUp","ArrowLeft"].includes(e.key))index=i===1?0:1;
    else if(e.key==="1"||e.key==="2")index=Number(e.key)-1;
    else if((e.key==="Enter"||e.code==="Space")&&i>=0)index=i;
    else return;
    e.preventDefault();e.stopImmediatePropagation();
    if(e.repeat)return;
    if(e.key.startsWith("Arrow"))options[index].focus({preventScroll:true});
    else choose(index);
  },true);
