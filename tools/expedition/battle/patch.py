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
    start=source.index('document.addEventListener("battle:start",()=>{',source.index('function battleVfxBlob('))
    end=source.index('const fireBlob=useMageFire?',start)
    section=source[start:end]
    assert section.count('reducedUiEffects()')==4, 'VFX motion controls have changed'
    return source[:start]+section.replace('reducedUiEffects()', 'reducedCityMotion()')+source[end:]

def patch_support(source):
    needle='const reduced=()=>reducedUiEffects();'
    assert source.count(needle)==1,'support motion controls have changed'
    return source.replace(needle,'const reduced=()=>reducedCityMotion();')
