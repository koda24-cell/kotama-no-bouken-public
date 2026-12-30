#!/usr/bin/env python3
import argparse, json, sys, traceback, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'review-town'))
import qa_home as H
import qa_mobile_3d as M
from qa_town_atelier import check
READ="""()=>{const c=document.querySelector('#home .home-antique-clock'), s=c.querySelector('svg'), h=document.querySelector('#home'), n=[...c.querySelectorAll('.clock-roman-numerals text')], r=c.getBoundingClientRect(), hr=h.getBoundingClientRect(), now=new Date();const cs=getComputedStyle(c);
return {ready:c.dataset.clockReady,display:cs.display,pointer:cs.pointerEvents,clock:[r.x,r.y,r.width,r.height],home:[hr.x,hr.y,hr.width,hr.height],preserve:s.getAttribute('preserveAspectRatio'),motion:matchMedia('(prefers-reduced-motion:reduce)').matches,second:now.getSeconds(), minute:now.getMinutes(),hour:now.getHours(),hands:[...c.querySelectorAll('[data-clock-hand]')].map(e=>({name:e.dataset.clockHand,angle:Number(e.getAttribute('transform').match(/rotate\\(([-.0-9]+)/)?.[1]),opacity:Number(getComputedStyle(e).opacity),display:getComputedStyle(e).display,stroke:getComputedStyle(e.querySelector('path')).strokeWidth,bbox:[e.getBBox().width,e.getBBox().height],strokes:[...e.querySelectorAll('path')].map(p=>parseFloat(getComputedStyle(p).strokeWidth)),fillOpacities:[...e.querySelectorAll('path')].map(p=>getComputedStyle(p).fill==='none'?0:parseFloat(getComputedStyle(p).fillOpacity))})),numerals:n.map(e=>({value:e.textContent,transform:e.getAttribute('transform'),size:getComputedStyle(e).fontSize,spacing:getComputedStyle(e).letterSpacing,box:[e.getBBox().width,e.getBBox().height]})),wave:getComputedStyle(document.querySelector('.home-chapter'),'::before').backgroundImage.includes('animateTransform')};}"""
def angle(d,n):return next(x['angle'] for x in d['hands'] if x['name']==n)
def close(a,b,lim=7):return abs((a-b+180)%360-180)<=lim
def run_case(p,g,out,report,engine,mode):
    p.emulate_media(reduced_motion=mode);p.wait_for_timeout(300)
    a=g.evaluate(READ)
    check(report,engine+' '+mode+' clock ready, oversized and circular',a['ready']=='true' and a['display']=='block' and a['pointer']=='none' and abs(a['clock'][2]-a['clock'][3])<2 and a['clock'][2]>a['home'][3] and a['clock'][0]+a['clock'][2]>a['home'][0]+a['home'][2] and a['preserve']=='xMidYMid meet',geometry=a)
    sec=next(x for x in a['hands'] if x['name']=='second')
    check(report,engine+' '+mode+' second hand visible, subtle and thin',sec['display']!='none' and .40<=sec['opacity']<=.55 and 1<=float(sec['stroke'].replace('px',''))<=1.5 and max(sec['strokes'])<=1.5,hand=sec)
    widths={x['name']:x['bbox'][0] for x in a['hands']}
    check(report,engine+' '+mode+' needle geometry and restrained contrast',widths['hour']<=10 and widths['minute']<=8 and widths['second']<=7 and all(max(x['strokes'])<=1.5 and x['opacity']<=.55 for x in a['hands']),widths=widths,hands=a['hands'])
    check(report,engine+' '+mode+' legible radially aligned Roman numerals',len(a['numerals'])==12 and all(x['transform'] is not None and x['transform'].startswith('rotate('+str(i*30)+' ') and x['size']=='60px' and float(x['spacing'].replace('px',''))>1 and x['box'][0]>10 and x['box'][1]>30 for i,x in enumerate(a['numerals'])),numerals=a['numerals'])
    check(report,engine+' '+mode+' actual device hour, minute & second',close(angle(a,'second'),6*a['second']) and close(angle(a,'minute'),6*a['minute']+a['second']/10,1) and close(angle(a,'hour'),30*(a['hour']%12)+a['minute']/2+a['second']/120,1),angles=a['hands'])
    H.shoot(p,out,mode+'-clock-a.png')
    p.wait_for_timeout(2150)
    b=g.evaluate(READ)
    H.shoot(p,out,mode+'-clock-b.png')
    check(report,engine+' '+mode+' second ticks',angle(a,'second')!=angle(b,'second') and close(angle(b,'second'),b['second']*6),a=angle(a,'second'),b=angle(b,'second'),local=b['second'])
    if mode=='reduce':
        check(report,engine+' reduced motion still disables contour animation',not b['wave'])
        # Compare rendered clock with a transient QA-only visibility override. This
        # does not ship or modify release assets; it confirms the second hand paints.
        hand=g.locator('[data-clock-hand="second"]')
        hand.evaluate("(e)=>e.style.visibility='hidden'")
        H.shoot(p,out,'qa-hidden-second.png')
        hand.evaluate("(e)=>e.style.removeProperty('visibility')")
        on=Image.open(out/(mode+'-clock-b.png')).convert('RGB')
        off=Image.open(out/'qa-hidden-second.png').convert('RGB')
        d=ImageChops.difference(on,off)
        n=sum(max(rgb)>15 for rgb in d.getdata())
        check(report,engine+' second hand produces rendered pixel changes',n>30,changed_pixels=n)
        (out/'qa-hidden-second.png').unlink()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:8765/');ap.add_argument('--out',default='qa-output');args=ap.parse_args()
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True);report={'checks':[],'physical_iphone':False}
    with sync_playwright() as p:
      fixture=M.get_fixture(p,args,out)
      for engine,mobile in [('chromium',False),('webkit',True)]:
        d=out/('mobile' if mobile else 'desktop');d.mkdir(exist_ok=True);browser=None
        try:
          browser=M.launch(p,engine)
          device=dict(p.devices.get('iPhone 13 landscape',p.devices['iPhone 13'])) if mobile else {'viewport':{'width':1366,'height':768},'device_scale_factor':1}
          device.pop('default_browser_type',None)
          if mobile:device.update(viewport={'width':844,'height':390},screen={'width':844,'height':390})
          ctx=browser.new_context(**device,locale='ja-JP',timezone_id='Asia/Tokyo',storage_state=fixture);page=ctx.new_page();page.set_default_timeout(12000)
          page.goto(args.url,wait_until='domcontentloaded',timeout=90000);game=M.resolve_game_frame(page)
          M.restore_home(page,game,d)
          for mode in ['no-preference','reduce']:run_case(page,game,d,report,engine,mode)
          # Capture an example where all three original SVG rotations are clearly
          # distinguishable, without changing the release's actual time behavior.
          from datetime import datetime, timezone, timedelta
          page.clock.set_fixed_time(datetime(2026,12,30,10,24,45,tzinfo=timezone(timedelta(hours=9))))
          page.emulate_media(reduced_motion='reduce')
          page.wait_for_timeout(1300)
          fixed=game.evaluate(READ)
          check(report,engine+' fixed-time composition sample',close(angle(fixed,'second'),270) and close(angle(fixed,'minute'),148.5,1),angles=fixed['hands'])
          H.shoot(page,d,'sample-102445.png')
          # At a fixed time and reduced motion, transiently disable only the
          # new texture masks. Unmasked controls are not shipped.
          texture=game.locator('g[mask="url(#kotama-clock-patina)"]')
          moving=game.locator('g[mask="url(#kotama-clock-hand-patina)"]')
          check(report,engine+' static texture and separately protected needles',texture.count()==1 and moving.count()==1 and game.locator('#kotama-clock-patina-grain').get_attribute('href').startswith('data:image/png;base64,'))
          texture.evaluate("(e)=>e.removeAttribute('mask')")
          moving.evaluate("(e)=>e.removeAttribute('mask')")
          H.shoot(page,d,'qa-unworn.png')
          texture.evaluate("(e)=>e.setAttribute('mask','url(#kotama-clock-patina)')")
          moving.evaluate("(e)=>e.setAttribute('mask','url(#kotama-clock-hand-patina)')")
          diff=ImageChops.difference(Image.open(d/'sample-102445.png').convert('RGB'),Image.open(d/'qa-unworn.png').convert('RGB'))
          changed=sum(max(p)>9 for p in diff.getdata())
          check(report,engine+' weathering affects real rendered pixels',changed>250,changed_pixels=changed)
          H.shoot(page,d,'sample-worn.png')
          page.emulate_media(reduced_motion='no-preference')
          H.click(game,'#town-entry-button');H.wait_screen(game,'town')
          H.click(game,"#town-service-menu [data-screen='home']");H.wait_screen(game,'home')
          check(report,engine+' original menu still works',H.normal_home(game))
        except Exception as e:
          check(report,engine+' actual home flow',False,error=str(e),trace=traceback.format_exc())
        finally:
          if browser:browser.close()
    report['passed']=all(x['passed'] for x in report['checks'])
    (out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
