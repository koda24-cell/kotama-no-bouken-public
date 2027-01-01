"""Apply before appending battle.js to script.js, no writes on import."""
def patch_script(source):
    group='extRenderEnemyGroup(group,e.members.map('
    assert source.count(group)==1
    source=source.replace(group,'renderExpeditionEnemies(group,e.members.map(')
    original = 'const node=typeof target==="string"?document.querySelector(`[data-party-id="${target}"]`):target;'
    replacement = '''const node=typeof target==="string"?document.querySelector(`#battle-party .battle-member[data-party-id="${target}"]`):target;
// The home poster uses the same IDs. Pin regenerated battle rows before measuring a floating number.
if(node?.matches?.(".battle-member")&&!node.dataset.previewRow)window.kotamaBattleRefreshFormationSlots?.();
'''
    assert source.count(original)==1, 'combatNumber lookup has changed'
    source=source.replace(original,replacement)
    # Keep normal-hit labels on the selected unit even if the enemy grid is rebuilt.
    begin=source.index('function executeAction(')
    end=source.index('const stats=effectiveStats(actor);if(actor.id==="mage"&&mageCompressionStacks',begin)
    end=source.index("\n",end)
    normal=source[begin:end]
    for value,target in [('dealt','chosen'),('second','secondTarget')]:
        old='combatNumber(displayEnemyNode(),`-${'+value+'}`,"damage")'
        assert normal.count(old)==1
        normal=normal.replace(old,old[:-1]+',false,enemyHitTargetNode('+target+'))')
    source=source[:begin]+normal+source[end:]
    signature='function combatNumber(target,text,kind="damage",persistent=false)'
    assert source.count(signature)==1
    source=source.replace(signature,signature[:-1]+',hitUnit=null)')
    marker='node.appendChild(n);setTimeout(()=>n.remove(),battleDelayMs(1350));'
    assert source.count(marker)==1
    source=source.replace(marker,'''if(hitUnit && node.contains(hitUnit) && matchMedia("(min-width:900px)").matches){
  const pic=hitUnit.querySelector("img")||hitUnit;
  const box=pic.getBoundingClientRect(),base=node.getBoundingClientRect();
  if(base.width&&base.height&&box.width){
    n.style.setProperty("left",100*(box.left+box.width*.5-base.left)/base.width+"%","important");
    n.style.setProperty("top",100*(box.top+box.height*.33-base.top)/base.height+"%","important");
    n.style.setProperty("margin","0","important");
    n.dataset.hitUnit=hitUnit.dataset.enemyId;
  }
}
'''+marker)
    # Tie presentation to the confirmed defender for this action. Earlier
    # renderers fell back to member zero for normal attacks and UNION numbers.
    for old,new in [
        ('  const damaged=target||$("battle-enemy")', '  const damaged=target||confirmedDefender()||$("battle-enemy")'),
        ('if(hitUnit && node.contains(hitUnit)', 'if(!hitUnit && kind==="damage" && node===displayEnemyNode())hitUnit=confirmedDefender();\nif(hitUnit && node.contains(hitUnit)'),
        ('  const existing=layer.querySelectorAll(".sp-damage-hit");','''  if(matchMedia("(min-width:900px)").matches && target!==host && a.width && a.height){
    const pic=(target.querySelector("img")||target).getBoundingClientRect();
    const repeat=[...layer.querySelectorAll(".sp-damage-hit")].filter(el=>el.dataset.impact===String(d.targetId)).length;
    const drift=repeat ? (repeat%2?1:-1)*Math.min(33,pic.width*.2) : 0;
    n.dataset.impact=String(d.targetId);
    n.style.left=(pic.left+pic.width*.5-a.left+drift)+"px";
    n.style.top=Math.max(44,pic.top+pic.height*.16-a.top)+"px";
  }
  const existing=layer.querySelectorAll(".sp-damage-hit");'''),
        ('  total.children[1].textContent=spDamageUi.total', '  total.dataset.hits=String(spDamageUi.count);\n  total.children[1].textContent=spDamageUi.total')
    ]:
        assert source.count(old)==1, old
        source=source.replace(old,new)
    # Use a single SP-cost expression for the existing action and its preview.
    cost='Math.max(1,Math.floor(skill.cost*(1-Math.min(.5,uniqueEquippedItems(actor).reduce((n,i)=>n+(i.spCostReduction||0),0)))))'
    assert source.count('actor.sp-='+cost+';')==1
    source=source.replace('actor.sp-='+cost+';', 'actor.sp-=battleArtCost(actor,skill);')
    source+='\nfunction battleArtCost(actor,skill){return '+cost+';}\n'
    # Keep the original warning input handling. The illustrated card owns
    # its own timing and is removed with the existing warning layer.
    for old,new in [
        ('document.body.appendChild(layer);\n  return new Promise(resolve=>{\n    let finished=false,timer;',
         'document.body.appendChild(layer);\n  battleRegalia?.introduce(layer);\n  return new Promise(resolve=>{\n    let finished=false,timer;'),
        ('    await wait(reducedUiEffects()?650:isMaouStage?4600:4000);',
         '''    const opening=!resumedBattle&&!battleState.tutorialMode&&battleRegalia?.curtain(overlay);
    await wait(opening?700:reducedUiEffects()?650:isMaouStage?4600:4000);
    if(opening)overlay.classList.remove("regalia-curtain");'''),
        ('function playBossEntryVfx(){','function playBossEntryVfx(){\n  if(battleRegalia?.land())return;'),
        ('  if(enemy?.name!=="魔王"){\n    arena.classList.add("enemy-pixel-defeating");',
         '  if(battleRegalia?.finish(enemy)){await wait(620);arena.classList.add("enemy-defeated");return;}\n  if(enemy?.name!=="魔王"){\n    arena.classList.add("enemy-pixel-defeating");')
    ]:
        assert source.count(old)==1,old
        source=source.replace(old,new)
    # The root event is shared by every monster in a mixed encounter.
    # Scope the cue to one unit, including early exits (healing, seals, KO).
    for old,new in [
        ('if(unit.ai)await extVariantAction(unit,turn,{preserveTaunt:true});',
         '''if(unit.ai){
      battleEmit("enemy:unit",{unit});
      try {await extVariantAction(unit,turn,{preserveTaunt:true});}
      finally {battleEmit("enemy:unit",{unit:null});}
    }'''),
        ('if(!node||spDamageUiSuppress(node,text,kind))return;',
         '''if(!node||spDamageUiSuppress(node,text,kind))return;
if(kind==="damage"&&node===displayEnemyNode()&&battleDirection?.hasScore())return;
'''),
        ('function animateEnemyAttack(){const display=',
         'function animateEnemyAttack(){if(battleDirection?.individual())return;const display='),
        ('  if(!character||requested<=0||character.hp<=0)return 0;',
         '''  if(!character||character.hp<=0)return 0;
  if(requested<=0){battleDirection?.blocked(character,options,"防御");return 0;}'''),
        ('  if(requested<=0)return 0;\n  requested=extAbsorbRoyalBarrier(character,requested,options);',
         '''  if(requested<=0){battleDirection?.blocked(character,options,"防御");return 0;}
  requested=extAbsorbRoyalBarrier(character,requested,options);
  if(requested<=0)battleDirection?.blocked(character,options,"吸収");'''),
        ('  const previousHp=character.hp, amount=Math.min(character.hp,requested);',
         '''  const encounter=battleState.enemy;
  const lead=battleDirection?.approach(character,requested,options)||0;
  if(lead){
    await wait(lead);
    if(encounter!==battleState.enemy||state.screen!=="battle")return 0;
  }
  const previousHp=character.hp, amount=Math.min(character.hp,requested);'''),
        ('  await wait(720);\n  return amount;', '  await wait(720-lead);\n  return amount;')
    ]:
        assert source.count(old)==1,old
        source=source.replace(old,new)
    start=source.index('document.addEventListener("battle:start",()=>{',source.index('function battleVfxBlob('))
    end=source.index('const fireBlob=useMageFire?',start)
    section=source[start:end]
    assert section.count('reducedUiEffects()')==4, 'VFX motion controls have changed'
    return source[:start]+section.replace('reducedUiEffects()', 'reducedCityMotion()')+source[end:]

def patch_support(source):
    needle='const reduced=()=>reducedUiEffects();'
    assert source.count(needle)==1,'support motion controls have changed'
    return source.replace(needle,'const reduced=()=>reducedCityMotion();')
