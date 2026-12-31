// Keep scene changes on the existing synchronous showScreen path. Animations
// are cosmetic and cancellable, not a condition of saving or taking input.
function animateTownTravel(el,from,to){
  const inCity=name=>townScreens.has(name)||name==="opening"||name==="start-select";
  if(from===to||!inCity(to)||!inCity(from)||reducedUiEffects()||!el.animate)return;
  const enter=(node,tag,frames,duration)=>{
    if(!node)return;
    const id="lumiere-"+tag;
    node.getAnimations().filter(a=>a.id===id).forEach(a=>a.cancel());
    node.animate(frames,{id,duration,easing:"cubic-bezier(.19,.76,.2,1)"});
  };
  enter(el,"scene",[{opacity:.38},{opacity:1}],235);
  const rail=el.querySelector(".opening-panel,.opening-select-panel,#home-service-menu,#town-service-menu,.town-room-actions,#guild-service-menu,#inn-service-menu,#shop-service-menu,#workshop-service-menu:not([hidden]),#skills-service-menu:not([hidden]),#formation-gallery-rail,.page-heading");
  enter(rail,"navigation",[{opacity:0,translate:"-12px 0"},{opacity:1,translate:"0 0"}],280);
  const label=el.querySelector(".home-title-block,.facility-greeting-line,.shop-greeting-line,.town-street-line,.workshop-greeting-line");
  enter(label,"caption",[{opacity:0,translate:"0 6px"},{opacity:1,translate:"0 0"}],310);
}

// Save and load are section dialogs. Keep Tab inside them, but yield to any
// nested native confirmation so cancelling an overwrite remains possible.
document.addEventListener("DOMContentLoaded",()=>{
  for(const panel of [$("save-dialog"),$("load-dialog")]){
    if(!panel)continue;
    const close=$(panel.id+"-close");
    let priorScreen;
    const guard=e=>{
      if(panel.hidden||document.querySelector("dialog[open]"))return;
      if(e.key==="Escape"){
        e.preventDefault();e.stopImmediatePropagation();close.click();return;
      }
      if(e.key!=="Tab")return;
      const buttons=[...panel.querySelectorAll("button:not(:disabled)")].filter(b=>b.getClientRects().length);
      const i=buttons.indexOf(document.activeElement);
      if(i<0||i===(e.shiftKey?0:buttons.length-1)){
        e.preventDefault();e.stopImmediatePropagation();
        (e.shiftKey?buttons.at(-1):buttons[0])?.focus();
      }
    };
    new MutationObserver(()=>{
      if(panel.hidden){
        window.removeEventListener("keydown",guard,true);
        if(priorScreen===state.screen&&(document.activeElement===document.body||panel.contains(document.activeElement)))$("list-button")?.focus({preventScroll:true});
      }else{
        priorScreen=state.screen;
        window.addEventListener("keydown",guard,true);
        close.focus({preventScroll:true});
      }
    }).observe(panel,{attributes:true,attributeFilter:["hidden"]});
  }
});
