#!/usr/bin/env python3
import argparse,json,traceback,time
from pathlib import Path
from types import SimpleNamespace
from playwright.sync_api import sync_playwright
from PIL import Image,ImageChops
import qa_home as H
import qa_mobile_3d as M

def check(report,name,ok,**detail):
    row={'name':name,'passed':bool(ok),**detail};report['checks'].append(row)
    print(json.dumps(row,ensure_ascii=False),flush=True)
    return bool(ok)
def screenshot(p,out,name):
    H.shoot(p,out,name)
def get_footer(g):
    return g.evaluate("""()=>{let f=document.querySelector('.game>.footer-controls'),s=document.querySelector('#system-message'),m=document.querySelector('.game>main'),r=f.getBoundingClientRect(),mr=m.getBoundingClientRect();return {height:r.height,gap:Math.round(r.top-mr.bottom),message:s.innerText,gameHeight:document.querySelector('.game').getBoundingClientRect().height,mainHeight:mr.height,footerStyle:getComputedStyle(f).gridRow,grid:getComputedStyle(document.querySelector('.game')).gridTemplateRows,pointer:matchMedia('(pointer:coarse)').matches}}""")
def inspect_menu(g,menu):
    return g.evaluate("""(id)=>{let m=document.querySelector(id),r=m.getBoundingClientRect(),els=[...m.querySelectorAll('button')].filter(e=>!e.hidden&&getComputedStyle(e).display!=='none'); return {menu:[r.x,r.y,r.width,r.height],scroll:[m.scrollHeight,m.clientHeight],buttons:els.map(e=>{let x=e.getBoundingClientRect();return {label:e.innerText,rect:[x.x,x.y,x.width,x.height],scroll:[e.scrollWidth,e.clientWidth,e.scrollHeight,e.clientHeight]}}),scrollable:getComputedStyle(m).overflowY}}""",menu)
def verify_scene(p,g,out,report,key,menu,mobile):
    rect=inspect_menu(g,menu)
    check(report,key+' all visible controls have width',all(b['rect'][2]>25 and b['rect'][3]>18 for b in rect['buttons']),menu=rect)
    check(report,key+' navigation can scroll if needed',rect['scroll'][0]<=rect['scroll'][1]+3 or rect['scrollable'] in ['auto','scroll'])
    if key=='town':
        no_overlap=g.evaluate("""()=>{const nav=document.querySelector('#town-service-menu'),bar=document.querySelector('.game > .topbar'); const a=nav.getBoundingClientRect(),b=bar.getBoundingClientRect();return b.x>=a.right-1 || b.bottom<=a.y+1 || b.y>=a.bottom-1}""")
        check(report,'town header does not cover service navigation',no_overlap)
    if mobile:
        f=get_footer(g);check(report,key+' mobile footer compact',f['height']<=33,footer=f)
    screenshot(p,out,key+'.png')
def play(p,g,out,report,mobile):
    # Real UI: actual game shell followed by same-origin mobile iframe when used.
    check(report,'home active',H.normal_home(g))
    stats=get_footer(g)
    if mobile: check(report,'home mobile footer compact',stats['height']<=33,footer=stats)
    anim=g.evaluate("""()=>{let s=getComputedStyle(document.querySelector('.home-chapter'),'::before');return {wave:s.backgroundImage.includes('animateTransform'),animation:s.animationName,motion:matchMedia('(prefers-reduced-motion:reduce)').matches}}""")
    check(report,'animated contour image attached',anim['wave'],style=anim)
    clockcheck=g.evaluate("""()=>{let c=document.querySelector('.home-antique-clock'); let a=[...c.querySelectorAll('[data-clock-hand]')].map(e=>({name:e.dataset.clockHand,angle:Number(e.getAttribute('transform').match(/rotate\\(([-.0-9]+)/)?.[1])}));return {ready:c.dataset.clockReady,paint:getComputedStyle(c).display,pe:getComputedStyle(c).pointerEvents,angles:a,second:new Date().getSeconds()}}""")
    check(report,'local-time clock is visible and non-interactive',clockcheck['ready']=='true' and clockcheck['paint']!='none' and clockcheck['pe']=='none',clock=clockcheck)
    a0=next(x['angle'] for x in clockcheck['angles'] if x['name']=='second')
    p.wait_for_timeout(1250)
    a1=g.evaluate("""()=>Number(document.querySelector('[data-clock-hand="second"]').getAttribute('transform').match(/rotate\\(([-.0-9]+)/)?.[1])""")
    check(report,'clock second hand follows actual device local time',a1!=a0 and abs(((a0-clockcheck['second']*6+180)%360)-180)<=12,angle_before=a0,angle_after=a1)
    for i in range(3):
        screenshot(p,out,f'home-wave-{i}.png')
        if i<2:p.wait_for_timeout(1850)
    # Verify visible frame changes inside fixed map region. Ignore static UI geometry.
    rect=g.locator('.home-chapter').bounding_box()
    # Child frame bounding box is in top page coordinates.
    im=[Image.open(out/f'home-wave-{i}.png').convert('RGB') for i in range(3)]
    ratio=im[0].width/p.viewport_size['width']
    x,y,w,h=[rect[k] for k in ('x','y','width','height')]
    box=(max(0,int(x*ratio)),max(0,int((y+h*.20)*ratio)),min(im[0].width,int((x+w*.50)*ratio)),min(im[0].height,int((y+h*.90)*ratio)))
    a=im[0].crop(box); delta=[]
    for img in im[1:]:
        d=ImageChops.difference(a,img.crop(box));delta.append(sum(max(v)>11 for v in d.getdata()))
    check(report,'contour movement measured in rendered frames',max(delta)>12,pixel_differences=delta,crop=box)
    p.emulate_media(reduced_motion='reduce')
    g.wait_for_function("""()=>matchMedia('(prefers-reduced-motion:reduce)').matches && !getComputedStyle(document.querySelector('.home-chapter'),'::before').backgroundImage.includes('animateTransform')""", timeout=5000)
    check(report,'reduced motion disables animated wave',not g.evaluate("getComputedStyle(document.querySelector('.home-chapter'),'::before').backgroundImage.includes('animateTransform')"))
    p.emulate_media(reduced_motion='no-preference')
    H.click(g,'#town-entry-button');H.wait_screen(g,'town')
    verify_scene(p,g,out,report,'town','#town-service-menu',mobile)
    H.click(g,"#town-service-menu [data-screen='guild']");H.wait_screen(g,'guild')
    H.finish_npc_greeting(g)
    verify_scene(p,g,out,report,'guild','#guild-service-menu',mobile)
    H.click(g,"#guild-service-menu [data-screen='town']");H.wait_screen(g,'town')
    H.click(g,"#town-service-menu [data-screen='training']");H.wait_screen(g,'training')
    H.finish_npc_greeting(g)
    verify_scene(p,g,out,report,'workshop','#workshop-service-menu',mobile)
    check(report,'workshop functionality remains visible',H.visible(g,'#progression-panel') and H.visible(g,'#workshop-service-menu [data-workshop-view="gear"]'))
    H.click(g,"#workshop-service-menu [data-screen='town']");H.wait_screen(g,'town')
    H.click(g,"#town-service-menu [data-screen='home']");H.wait_screen(g,'home')
    check(report,'actual route town → guild → workshop → home completed',H.normal_home(g))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:8765/');ap.add_argument('--out',default='qa-output');args=ap.parse_args();out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    report={'checks':[],'physical_iphone':False}
    with sync_playwright() as p:
        fixture=M.get_fixture(p,args,out)
        for engine,mobile in [('chromium',False),('webkit',True)]:
            d=out/('mobile' if mobile else 'desktop');d.mkdir(exist_ok=True)
            browser=None;page=None
            try:
                browser=M.launch(p,engine)
                device=(dict(p.devices.get('iPhone 13 landscape',p.devices['iPhone 13'])) if mobile else {'viewport':{'width':1366,'height':768},'device_scale_factor':1})
                device.pop('default_browser_type',None)
                if mobile:device.update(viewport={'width':844,'height':390},screen={'width':844,'height':390})
                ctx=browser.new_context(**device,locale='ja-JP',storage_state=fixture); page=ctx.new_page(); page.set_default_timeout(12000)
                page.goto(args.url,wait_until='domcontentloaded',timeout=90000);game=M.resolve_game_frame(page)
                M.restore_home(page,game,d)
                play(page,game,d,report,mobile)
            except Exception as e:
                check(report,engine+' real UI flow',False,error=str(e),trace=traceback.format_exc())
                if page:
                    try:screenshot(page,d,'failure.png')
                    except Exception:pass
            finally:
                if browser:browser.close()
    report['passed']=all(x['passed'] for x in report['checks'])
    (out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
