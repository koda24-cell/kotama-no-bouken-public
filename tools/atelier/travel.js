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

