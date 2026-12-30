import sys,json,traceback,time
from pathlib import Path
from types import SimpleNamespace
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'review-town'))
import qa_home as H
import qa_mobile_3d as M
out=Path('qa-output');out.mkdir(exist_ok=True)
args=SimpleNamespace(url='http://127.0.0.1:8765/')
READ="""()=>{const b=document.querySelector('#start-button'),r=b.getBoundingClientRect(),s=getComputedStyle(b),p=getComputedStyle(b,'::before'),a=getComputedStyle(b,'::after'),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return {text:b.innerText,box:[r.x,r.y,r.width,r.height],visible:r.width>0&&r.height>0,enabled:!b.disabled&&b.getAttribute('aria-disabled')!=='true',hit:hit===b||b.contains(hit),vector:s.backgroundImage.includes('data:image/svg+xml'),after:a.display,animation:p.animationName,position:p.backgroundPosition,light:p.getPropertyValue('--departure04-light-x'),opacity:p.opacity,screen:document.body.dataset.screen,viewport:[innerWidth,innerHeight]}}"""
res={}
with sync_playwright() as p:
    fixture=M.get_fixture(p,args,out)
    for engine,mode in [('chromium','desktop'),('chromium','mobile'),('webkit','mobile')]:
        name=engine+'-'+mode
        d=out/name;d.mkdir(exist_ok=True);report={};res[name]=report
        browser=None
        try:
            browser=M.launch(p,engine)
        except Exception as e:
            report.update(unavailable=str(e))
            continue
        try:
            if mode=='desktop':
                device={'viewport':{'width':1366,'height':768},'device_scale_factor':1}
            elif engine=='webkit':
                device=dict(p.devices.get('iPhone 13 landscape',p.devices['iPhone 13']));device.pop('default_browser_type',None)
                device.update(viewport={'width':844,'height':390},screen={'width':844,'height':390})
            else:
                device={'is_mobile':True,'has_touch':True,'device_scale_factor':2,'viewport':{'width':844,'height':390},'screen':{'width':844,'height':390}}
            context=browser.new_context(**device,locale='ja-JP',storage_state=fixture)
            page=context.new_page();page.set_default_timeout(12000)
            page.goto(args.url,wait_until='domcontentloaded',timeout=90000)
            game=M.resolve_game_frame(page)
            M.restore_home(page,game,d)
            samples=[]
            for i in range(3):
                samples.append(game.evaluate(READ))
                if i<2:page.wait_for_timeout(1700)
            report['samples']=samples
            a=samples[0]
            assert a['visible'] and a['enabled'] and a['hit'] and 'ダンジョンに行く' in a['text'],a
            assert a['vector'] and a['after']=='none' and a['animation']=='departure04-drift',a
            assert len({x['position'] for x in samples})>1,samples
            H.shoot(page,d,'home.png')
            game.locator('#start-button').screenshot(path=str(d/'button.png'))
            page.emulate_media(reduced_motion='reduce');page.wait_for_timeout(250)
            reduced=game.evaluate(READ);report['reduced']=reduced
            assert reduced['animation']=='none',reduced
            page.emulate_media(reduced_motion='no-preference')
            if mode=='mobile':game.locator('#start-button').tap(timeout=12000)
            else:H.click(game,'#start-button')
            H.wait_screen(game,'field',timeout=30000)
            H.shoot(page,d,'entry.png')
            report['entered_field']=True;report['passed']=True
        except Exception as e:
            report.update(passed=False,error=str(e),trace=traceback.format_exc())
            print(report['trace'],flush=True)
            try:H.shoot(page,d,'failure.png')
            except Exception:pass
        finally:browser.close()
        print(name,json.dumps(report,ensure_ascii=False),flush=True)
(out/'departure04-results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
assert res['chromium-desktop'].get('passed') and res['chromium-mobile'].get('passed'),res
assert res['webkit-mobile'].get('passed') or res['webkit-mobile'].get('unavailable'),res
