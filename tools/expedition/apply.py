"""Assemble the expedition revision over the approved, unmodified PC build."""
from pathlib import Path
import argparse, hashlib, json, re
from field.patch import patch as cartography
from battle.patch import patch_script, patch_support

ROOT=Path(__file__).resolve().parent

def once(data,old,new):
    if data.count(old)!=1:
        raise ValueError(f"Expected one match for {old!r}")
    return data.replace(old,new)

def inventory(data):
    for a,b in [
        ('const atlas=fieldTraining?state.screen==="home":trainingContext==="skills";',
         'const atlas=fieldTraining||trainingContext==="skills";'),
        (' };$("field-inventory-items-tab").onclick=render;', ' ExpeditionLedger.pack(rows);\n };$("field-inventory-items-tab").onclick=render;'),
        ('b.textContent+" ";action();','b.textContent+" ";action();ExpeditionLedger.change();'),
        ('dlg.showModal();dlg.onclose=()=>{restoreFieldTrainingPanel();','dlg.showModal();ExpeditionLedger.open();dlg.onclose=()=>{restoreFieldTrainingPanel();'),
        ('String(b.dataset.statusId===c.id)));','String(b.dataset.statusId===c.id)));\n  ExpeditionLedger.sync();'),
        (' };select.onchange=render;render();','  ExpeditionLedger.sync();\n };select.onchange=render;render();'),
        ('<p>探索中に使えるスキルがありません。</p>\';return;', '<p>探索中に使えるスキルがありません。</p>\';ExpeditionLedger.sync();return;'),
        ('try{return renderProgressionPanelUnsafe();}', 'try{renderProgressionPanelUnsafe();if(box.closest("#field-inventory-dialog[open]")) ExpeditionLedger.sync();}'),
    ]:
        data=once(data,a,b)
    # Use the existing SE engine so the same volume, mute and priority rules apply.
    data=once(data,'const settings={move:[610,',
        'const settings={page:[495,.061,"triangle",.026],trinket:[1450,.074,"sine",.022],gear:[770,.047,"triangle",.032],move:[610,')
    data=once(data,'sound("select");if($("bgm-toggle")?.checked)startBgm();});',
        'sound(b.dataset.expeditionCue||"select");if($("bgm-toggle")?.checked)startBgm();});')
    return data

def assemble(src,parts):
    files={}
    def get(name):
        return (src/name).read_text()
    def fragment(part,ext):
        return (ROOT/part/(('trail' if part=='story' else part)+'.'+ext)).read_text().strip()+'\n'
    html=get('index.html')
    script=inventory(get('script.js'))
    files['shop-shelf.js']=once(get('shop-shelf.js'),'  function artFor(card, key) {',
        '  window.KotamaShopArt.forLedger = key => artFor(document.createElement("span"), key);\n  function artFor(card, key) {')
    # Share the existing star chart artwork and layout with the dungeon.
    start=html.index('body[data-screen="home"] #field-inventory-dialog #progression-panel:has(>[data-chart])')
    end=html.index('</style>',start)
    html=html[:start]+html[start:end].replace('body[data-screen="home"] #field-inventory-dialog','body:is([data-screen="home"],[data-screen="field"]) #field-inventory-dialog')+html[end:]
    if 'field' in parts:
        files['field/field-render.js']=cartography(get('field/field-render.js'))
    if 'battle' in parts:
        script=patch_script(script)
        script=once(script,'  await battleVfxSleep(peak);','  battleEmit("vfx:launch",{targetVisual,fx,safeKind,peak,action:battleState._evAction});\n  await battleVfxSleep(peak);')
        script+="\n"+(ROOT/"battle/arts.js").read_text()
        script+="\n"+(ROOT/"battle/direction.js").read_text()
        script+="\n"+(ROOT/"battle/regalia.js").read_text()
        script+="\n"+(ROOT/"battle/rewards.js").read_text()
        files['battle-support-vfx.js']=patch_support(get('battle-support-vfx.js'))
    style=''
    for part in parts:
        style+='\n'+fragment(part,'css')
        if part=='story':
            files['field.js']=get('field.js')+'\n'+fragment(part,'js')
        else:
            script+='\n'+fragment(part,'js')
    files['script.js']=script
    if 'battle' in parts:
        style+='\n'+(ROOT/'battle/arts.css').read_text()
        style+='\n'+(ROOT/'battle/direction.css').read_text()
        style+='\n'+(ROOT/'battle/regalia.css').read_text()
        style+='\n'+(ROOT/'battle/rewards.css').read_text()
    for name,content in files.items():
        pattern=r'(src="\./'+re.escape(name)+r'\?v=)[^"]+'
        html,n=re.subn(pattern,lambda m:m[1]+'expedition-'+hashlib.sha256(content.encode()).hexdigest()[:12],html)
        if n!=1: raise ValueError(name)
    files['index.html']=once(html,'</body>','<style id="expedition-revision">'+style+'</style>\n</body>')
    return files

def build(src,out,parts,check=True):
    files=assemble(src,parts)
    digests={key:{'before':hashlib.sha256((src/key).read_bytes()).hexdigest(),
                  'after':hashlib.sha256(value.encode()).hexdigest()} for key,value in files.items()}
    if check and digests!=json.loads((ROOT/'revision.json').read_text()):
        raise ValueError('Expedition input or output digest mismatch')
    for key,value in files.items():
        target=out/key
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(value.encode())
    return digests

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('site',type=Path)
    args=parser.parse_args()
    build(args.site,args.site,['inventory','field','battle','story'])
