  // A quiet aside changes only the existing caption. Never take input from
  // an explicit conversation, a tutorial, a purchase or a dismissed caption.
  function onIdle(){
    if(!eligible()||idleFired||busy()||resting||document.querySelector("dialog[open]"))return;
    const kind=screen(), lines=idleLines[kind];
    const line=document.querySelector(kind==="inn"?"#inn .facility-greeting-line p":"#training .workshop-greeting-line p");
    const visible=()=>screen()===kind&&eligible()&&!busy()&&!resting&&!document.querySelector("dialog[open]")&&
      line&&!line.closest("[hidden]")&&line.getClientRects().length&&getComputedStyle(line).visibility==="visible";
    if(!visible())return;
    const original=line.textContent;
    const motion=!matchMedia("(prefers-reduced-motion: reduce)").matches;
    const reveal=()=>{
      if(!visible()||line.textContent!==original)return;
      idleFired=true;
      line.textContent=lines[idleCount++%lines.length];
      if(motion)line.animate([{opacity:0},{opacity:1}],{duration:430,easing:"ease-out"});
    };
    line.setAttribute("aria-live","polite");
    if(!motion){reveal();return;}
    line.animate([{opacity:1},{opacity:0}],{duration:170,easing:"ease-in"});
    idleTimer=setTimeout(reveal,165);
  }
