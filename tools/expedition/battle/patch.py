"""Apply before appending battle.js to script.js, no writes on import."""
def patch_script(source):
    original = 'const node=typeof target==="string"?document.querySelector(`[data-party-id="${target}"]`):target;'
    replacement = '''const node=typeof target==="string"?document.querySelector(`#battle-party .battle-member[data-party-id="${target}"]`):target;
// The home poster uses the same IDs. Pin regenerated battle rows before measuring a floating number.
if(node?.matches?.(".battle-member")&&!node.dataset.previewRow)window.kotamaBattleRefreshFormationSlots?.();
'''
    assert source.count(original)==1, 'combatNumber lookup has changed'
    source=source.replace(original,replacement)
    start=source.index('document.addEventListener("battle:start",()=>{',source.index('function battleVfxBlob('))
    end=source.index('const fireBlob=useMageFire?',start)
    section=source[start:end]
    assert section.count('reducedUiEffects()')==4, 'VFX motion controls have changed'
    return source[:start]+section.replace('reducedUiEffects()', 'reducedCityMotion()')+source[end:]

def patch_support(source):
    needle='const reduced=()=>reducedUiEffects();'
    assert source.count(needle)==1,'support motion controls have changed'
    return source.replace(needle,'const reduced=()=>reducedCityMotion();')
