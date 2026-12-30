import sys,json,traceback,time
from pathlib import Path
from types import SimpleNamespace
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'review-town'))
import qa_home as H
import qa_mobile_3d as M
out=Path('qa-output');out.mkdir(exist_ok=True)
args=SimpleNamespace(url='http://127.0.0.1:8765/')
READ=r'''()=>{const q=s=>document.querySelector(s);const box=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom}};const members=[...document.querySelectorAll('#home-party .home-poster-member')].map(box).filter(r=>r.w&&r.h);const party={x:Math.min(...members.map(r=>r.x)),y:Math.min(...members.map(r=>r.y)),right:Math.max(...members.map(r=>r.right)),bottom:Math.max(...members.map(r=>r.bottom))};const b=q('#start-button'),r=box(b),s=getComputedStyle(b),p=getComputedStyle(b,'::before'),a=getComputedStyle(q('.home-actions'),'::after'),hit=document.elementFromPoint(r.x+r.w/2,r.y+r.h/2);return {text:b.innerText,button:r,home:box(q('#home')),chapter:box(q('.home-chapter')),progress:box(q('#home-chapter-progress')),party,memberCount:members.length,nav:box(q('#home-service-menu')),visible:r.w>0&&r.h>0,enabled:!b.disabled&&b.getAttribute('aria-disabled')!=='true',hit:hit===b||b.contains(hit),vector:s.backgroundImage.includes('data:image/svg+xml'),rim:a.backgroundImage.includes('data:image/svg+xml')&&a.display==='block',rimHeight:parseFloat(a.height),animation:p.animationName,position:p.backgroundPosition,opacity:p.opacity,screen:document.body.dataset.screen,viewport:[innerWidth,innerHeight],warning:q('#start-warning')?.textContent}}'''
res={}
with sync_playwright() as p:
    fixture=M.get_fixture(p,args,out)
    for engine,mode in [('chromium','desktop'),('chromium','desktop-tall'),('chromium','mobile'),('chromium','mobile-small')]:
        name=engine+'-'+mode
        d=out/name;d.mkdir(exist_ok=True);report={};res[name]=report
        browser=None
        try:
            browser=M.launch(p,engine)
        except Exception as e:
            report.update(unavailable=str(e))
            continue
        try:
            if mode.startswith('desktop'):
                device={'viewport':{'width':1363 if mode=='desktop-tall' else 1366,'height':936 if mode=='desktop-tall' else 768},'device_scale_factor':1}
            elif engine=='webkit':
                device=dict(p.devices.get('iPhone 13 landscape',p.devices['iPhone 13']));device.pop('default_browser_type',None)
                device.update(viewport={'width':667 if mode=='mobile-small' else 844,'height':375 if mode=='mobile-small' else 390},screen={'width':667 if mode=='mobile-small' else 844,'height':375 if mode=='mobile-small' else 390})
            else:
                device={'is_mobile':True,'has_touch':True,'device_scale_factor':2,'viewport':{'width':667 if mode=='mobile-small' else 844,'height':375 if mode=='mobile-small' else 390},'screen':{'width':667 if mode=='mobile-small' else 844,'height':375 if mode=='mobile-small' else 390}}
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
            assert a['vector'] and a['rim'] and a['animation']=='departure04-drift',a
            h,b,ch,pr,pa=[a[k] for k in ['home','button','chapter','progress','party']]
            assert 0 < (h['bottom']-b['bottom'])/h['h'] < .135,a
            assert abs(ch['x']-b['x']) <= 2 and abs(ch['w']-b['w']) <= 2,a
            assert 0 <= b['y']-pr['bottom'] <= 22,a
            assert abs(a['rimHeight']-b['h']) <= 1,a
            assert a['memberCount']>=1,a
            assert pa['right'] <= b['x']+1 or pa['y']>=b['bottom'] or pa['bottom']<=b['y'],a
            assert len({x['position'] for x in samples})>1,samples
            H.shoot(page,d,'home.png')
            game.locator('#start-button').screenshot(path=str(d/'button.png'))
            page.emulate_media(reduced_motion='reduce');page.wait_for_timeout(250)
            reduced=game.evaluate(READ);report['reduced']=reduced
            assert reduced['animation']=='none',reduced
            page.emulate_media(reduced_motion='no-preference')
            if mode.startswith('mobile'):game.locator('#start-button').tap(timeout=12000)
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
(out/'home-harmony-results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
assert all(r.get('passed') for r in res.values()),res
