"""Scoped home cache bust + mobile 3D load/recovery changes. Strict anchor checks."""
import sys,re
from pathlib import Path

def once(s,a,b):
    n=s.count(a)
    if n!=1: raise ValueError(f'expected one anchor, got {n}: {a[:100]}')
    return s.replace(a,b,1)

def field(s):
    s=once(s,"const BASE = './assets/3d/dungeons/b1_ancient_forest/';","const BASE = new URL('../assets/3d/dungeons/b1_ancient_forest/', import.meta.url);")
    a=s.index('async function boundedAsset(file,timing){')
    b=s.index('// Downscale ordinary shared GLB image textures',a)
    s=s[:a]+'''// On mobile, slow transfers get more time; retry bypasses a stale HTTP cache.
// Use the module-relative asset path, and report which phase failed.
async function boundedAsset(file,timing,attempt=0){
  const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),PHONE_VIEW?45000:20000);
  let started=timing?performance.now():0,phase='fetchMs';
  addLoadTimingAsset(timing,'attempts',1);
  try{
    const url=new URL(file,BASE);
    const response=await fetch(url,{signal:controller.signal,cache:attempt?'reload':'default'});
    if(!response.ok)throw Error('HTTP '+response.status);
    const data=await response.arrayBuffer();clearTimeout(timer);
    if(data.byteLength<20)throw Error('GLBが短すぎます');
    const header=new DataView(data);
    if(header.getUint32(0,true)!==0x46546c67||header.getUint32(4,true)!==2||header.getUint32(8,true)!==data.byteLength)throw Error('GLBの形式またはサイズが不正です');
    addLoadTimingAsset(timing,'bytes',data.byteLength);
    if(timing){addLoadTimingAsset(timing,phase,performance.now()-started);started=performance.now();}
    phase='parseMs';
    // If mobile image decoding failed, use the browser image element decoder
    // on a subsequent attempt instead of the ImageBitmap path.
    return await (PHONE_VIEW&&attempt?phoneRetryLoader:loader).parseAsync(data,new URL('.',url).href);
  }catch(cause){
    addLoadTimingAsset(timing,'failures',1);
    const reason=cause?.name==='AbortError'?'通信タイムアウト':String(cause?.message||cause);
    const error=new Error(file+' ['+(phase==='fetchMs'?'取得':'解析')+'] '+reason);
    error.asset=file;error.phase=phase;error.cause=cause;throw error;
  }finally{if(timing)addLoadTimingAsset(timing,phase,performance.now()-started);clearTimeout(timer);}
}
const phoneRetryLoader=new GLTFLoader();
phoneRetryLoader.register(parser=>{
  const textureLoader=new THREE.TextureLoader(parser.options.manager);
  textureLoader.setCrossOrigin(parser.options.crossOrigin);
  textureLoader.setRequestHeader(parser.options.requestHeader);
  parser.textureLoader=textureLoader;
  return {name:'KotamaPhoneImageRetry'};
});
'''+s[b:]
    s=once(s,'retryLoad(()=>boundedAsset(file,timing))','retryLoad(attempt=>boundedAsset(file,timing,attempt))')
    s=once(s,'let next=0,error=null;\n  async function worker(){','let next=0,error=null;\n  async function worker(){')
    s=once(s,"try{await load(file);onDone();}catch(e){error=e;}","try{if(PHONE_VIEW)window.Kotama3DLoading?.waiting?.('素材 '+next+'/'+files.length+' を読み込み中');await load(file);onDone();}catch(e){error=e;}")
    s=once(s,'function recoverFloor(key,error){\n','function recoverFloor(key,error){\n if(curKey()!==key||document.body.dataset.screen!==\'field\')return;\n')
    s=once(s,"window.Kotama3DLoading?.fail('3Dマップの読み込みに失敗しました');","window.Kotama3DLoading?.fail('3Dマップの読み込みに失敗しました',error?.asset ? (error.asset.split('/').pop()+' · '+(error.phase==='fetchMs'?'素材取得':'素材解析')) : '3D描画またはマップ組み立て');")
    s=once(s,"const anime=animeTrialOn(fieldState.area,fieldState.floor,location.search);","const anime=animeTrialOn(fieldState.area,fieldState.floor,location.search)&&!g.phonePlain3D&&(!PHONE_VIEW||g.renderer.extensions.has('EXT_color_buffer_float')||g.renderer.extensions.has('EXT_color_buffer_half_float'));")
    s=once(s,"}catch(e){recoverFloor(curKey(),e);return;}\n  if(timing)markLoadTiming(timing,'first-render-returned');","""}catch(e){
    if(PHONE_VIEW&&anime){
      // Only the optional outline pass is reduced. The same 3D scene,
      // terrain, input, map, collision and save remain intact.
      console.warn('[field-3d] mobile outline unavailable; retrying direct 3D',e);
      try{g.animeTrial?.dispose();}catch(_){}g.animeTrial=null;g.phonePlain3D=true;
      try{g.renderer.render(g.scene,g.camera);}catch(fatal){recoverFloor(curKey(),fatal);return;}
    }else{recoverFloor(curKey(),e);return;}
  }
  if(timing)markLoadTiming(timing,'first-render-returned');""")
    return s

def index(s):
    s,n=re.subn(r'(css/17-home-poster\.css\?v=)[^"\']+',r'\g<1>20261230-home-atelier-v1',s)
    if n!=1: raise ValueError('home stylesheet anchor count '+str(n))
    s,n=re.subn(r'(field/field-3d-view\.js\?v=)[^"\']+',r'\g<1>20261230-mobile-recovery-v1',s)
    if n!=1: raise ValueError('3D script anchor count '+str(n))
    s=once(s,'<h2>LOADING<span class="loading-dots"','<h2><span data-loading-title>LOADING</span><span class="loading-dots"')
    s=once(s,'<span data-loading-stage>0% · 初期化</span>','<span data-loading-stage>0% · 初期化</span><span data-loading-detail hidden></span>')
    s=once(s,"function hide(){stopTips();clearTimeout(timeout);const el=get();if(el)el.hidden=true;}","function hide(){stopTips();clearTimeout(timeout);const el=get();if(el){el.hidden=true;delete el.dataset.loadState;}}")
    s=once(s,"el.hidden=false;startTips();\n      const actions=el.querySelector('[data-loading-recovery]');","el.hidden=false;el.dataset.loadState='loading';startTips();\n      const title=el.querySelector('[data-loading-title]');if(title)title.textContent='LOADING';\n      const detail=el.querySelector('[data-loading-detail]');if(detail){detail.hidden=true;detail.textContent='';}\n      const actions=el.querySelector('[data-loading-recovery]');")
    s=once(s,"if(label)label.textContent+=' · 読み込み待機中';if(actions)actions.hidden=false;","if(label)label.textContent+=' · 読み込み待機中';el.dataset.loadState='waiting';if(actions)actions.hidden=false;")
    s=once(s,"function fail(message){","function fail(message,info){")
    s=once(s,"const el=get();if(!el)return;el.hidden=false;startTips();\n      const label=el.querySelector('[data-loading-stage]');","const el=get();if(!el)return;el.hidden=false;el.dataset.loadState='failed';stopTips();\n      const title=el.querySelector('[data-loading-title]');if(title)title.textContent='読み込みエラー';\n      const detail=el.querySelector('[data-loading-detail]');if(detail){detail.textContent=String(info||'再試行するか、ホームへ戻ってください。').slice(0,120);detail.hidden=false;}\n      const label=el.querySelector('[data-loading-stage]');")
    # Keep recovery controls clearly visible in the constrained iOS visual viewport.
    anchor='  </style>\n  <script>\n  (()=>{'
    # Insert before the dedicated field-fullscreen style; no dependency on sanitized color vars.
    s=once(s,'<style id="field-fullscreen-layout">','''<style id="mobile-3d-recovery">
#kotama-3d-loading [data-loading-detail]{grid-column:1/-1;color:#bdc5ca;font-size:12px;overflow-wrap:anywhere;text-align:right}
#kotama-3d-loading [data-loading-detail][hidden]{display:none!important}
#kotama-3d-loading[data-load-state="failed"] .loading-spinner,
#kotama-3d-loading[data-load-state="failed"] .loading-dots{visibility:hidden!important;animation:none!important}
#kotama-3d-loading[data-load-state="failed"] h2{font-size:17px!important;letter-spacing:.05em!important;color:#ebd09c!important}
#kotama-3d-loading:is([data-load-state="waiting"],[data-load-state="failed"]) [data-loading-recovery]:not([hidden]){
 display:flex!important;flex-wrap:wrap!important;gap:8px!important;justify-content:flex-end!important;pointer-events:auto!important;visibility:visible!important
}
#kotama-3d-loading [data-loading-recovery] button{min-height:44px!important;background:#15222d!important;border:1px solid #aa895a!important;border-radius:4px!important;color:#f4e8cf!important;touch-action:manipulation!important}
#kotama-3d-loading [data-loading-recovery] button:focus-visible{outline:2px solid #f2cf8c!important;outline-offset:3px}
@media(max-height:480px){
 #kotama-3d-loading{padding:12px max(14px,env(safe-area-inset-right)) max(10px,env(safe-area-inset-bottom))!important}
 #kotama-3d-loading:is([data-load-state="waiting"],[data-load-state="failed"]) #kotama-loading-tip{top:24%!important;width:78vw!important}
 #kotama-3d-loading:is([data-load-state="waiting"],[data-load-state="failed"]) .loading-inner{width:min(380px,100%)!important;gap:5px 9px!important}
 #kotama-3d-loading [data-loading-recovery]{margin:0 0 4px!important}
}
@media(max-width:480px) and (orientation:portrait){
 #kotama-3d-loading{padding:16px 12px max(18px,env(safe-area-inset-bottom))!important}
 #kotama-3d-loading:is([data-load-state="failed"],[data-load-state="waiting"]) #kotama-loading-tip{top:34%!important}
}
</style>
<style id="field-fullscreen-layout">''')
    return s

if __name__=='__main__':
    root=Path(sys.argv[1])
    for path,fn in [('field/field-3d-view.js',field),('index.html',index)]:
        p=root/path
        old=p.read_bytes().decode('utf-8')
        new=fn(old)
        p.write_bytes(new.encode('utf-8'))
        print(path,len(old.encode()),len(new.encode()))
