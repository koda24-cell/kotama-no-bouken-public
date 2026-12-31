  // Hide the transcript without closing the modal or changing the current line.
  // Keep the text box in layout so the portrait stays anchored to the same point.
  let lastControl=null, followHistory=true;
  function showSceneOnly(on) {
    const d=dialog();
    if(!d?.open)return;
    const cover=d.querySelector(".scene-return");
    d.toggleAttribute("data-scenery",on);
    if(on){
      lastControl=document.activeElement;
      cover.hidden=false;
      cover.focus({preventScroll:true});
    }else{
      cover.hidden=true;
      const old=lastControl;
      lastControl=null;
      (old?.isConnected && old.getClientRects().length && d.contains(old) ? old : d.querySelector(".scene-hide")).focus({preventScroll:true});
    }
  }
  document.addEventListener("keydown",e=>{
    const d=dialog();
    if(!d?.open||e.altKey||e.metaKey||e.ctrlKey||e.isComposing)return;
    const viewing=d.hasAttribute("data-scenery");
    const hotkey=e.code==="KeyH"||e.key==="h"||e.key==="H";
    if(!hotkey&&!viewing)return;
    if(e.key==="Tab")return;
    e.preventDefault();e.stopImmediatePropagation();
    if(e.repeat)return;
    if(hotkey||e.key==="Escape"||e.key==="Enter"||e.code==="Space")showSceneOnly(!viewing);
  },true);
  document.addEventListener("DOMContentLoaded",()=>{
    const d=dialog();
    if(!d)return;
    d.querySelector(".scene-hide").addEventListener("click",()=>showSceneOnly(true));
    d.querySelector(".scene-return").addEventListener("click",()=>showSceneOnly(false));
    const history=d.querySelector(".talk-history");
    history.addEventListener("scroll",()=>{
      if(history.getAnimations({subtree:true}).some(a=>a.id==="lumiere-log"))return;
      followHistory=history.scrollHeight-history.clientHeight-history.scrollTop<3;
    },{passive:true});
    // Only pin the newest message when the reader has not scrolled back.
    new ResizeObserver(()=>{
      if(d.open && followHistory) history.scrollTop=history.scrollHeight;
    }).observe(history);
  });
