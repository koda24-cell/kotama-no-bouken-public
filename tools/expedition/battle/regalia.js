// Boss chapter cards and impact cues. Artwork comes from the active encounter.
// Everything follows the stage, warning, damage and result clocks.
function installRegalia({battle,enabled,motion,make,transient,locate,effect,recoil,
  paintContext,ring,lance,stroke,glow,pi,tau,sat,out}){
  const themes={
    'verdilia-boss':{hue:'#ffc369',ink:'#ad5519',title:'陽だまりを喰らう狼王',floor:'第１層　 ◆　３Ｆ'},
    'crystalia-boss':{hue:'#93ecff',ink:'#265ea4',title:'氷華の番人',floor:'第２層　 ◆　６Ｆ',ice:true}
  };
  const live=()=>enabled()&&motion()&&!battleState.tutorialMode;
  const theme=()=>themes[battleState.enemy?.variantId];
  const host=document.getElementById('battle-enemy');
  const picture=id=>[...host.querySelectorAll('[data-enemy-id]')].find(n=>n.dataset.enemyId===id)?.querySelector('img')
    ||host.querySelector('.enemy-image');
  function curtain(overlay){
    if(!theme()||!live())return false;
    overlay.classList.add('regalia-curtain');
    overlay.style.setProperty('--veil',battleDelayMs(700)+'ms');
    document.getElementById('stage-transition-title').textContent=theme().floor;
    return true;
  }
  function introduce(layer){
    const e=battleState.enemy,c=theme();
    if(!live()||!c)return;
    layer.classList.add('regalia');
    layer.setAttribute('aria-label',c.floor+'　'+c.title+'　'+e.name);
    layer.style.setProperty('--ember',c.hue);
    layer.style.setProperty('--shade',c.ink);
    const frame=make('div','regalia-scene',layer);
    const wheel=make('div','regalia-wheel',frame);
    const repeat=(n,path)=>Array.from({length:n},(_,i)=>'<g transform="rotate('+i*360/n+')">'+path+'</g>').join('');
    const sigil=c.ice?'M0 -202L10 -163L0 -117L-10 -163Z M-13 -166L0 -153L13 -166':'M0 -207Q0 -178 14 -158L0 -126L-14 -158Q0 -178 0 -207Z';
    wheel.innerHTML='<svg viewBox="-220 -220 440 440" stroke="currentColor" fill="none" stroke-width=".76">'+
      '<circle r="187"/><circle r="181" stroke-dasharray="1 5"/><circle r="160"/><circle r="154"/>'+
      repeat(12,'<path d="'+sigil+'"/><path d="M0 -185L4 -164L0 -138L-4 -164Z" fill="currentColor"/><path d="M0 -160Q30 -121 80 -139 M5 -187Q40 -204 89 -165"/>')+
      repeat(48,'<path d="M0 -186V-175"/>')+'</svg>';
    const art=make('img','regalia-image',frame);
    art.alt='';art.src=e.image;
    if(c.ice)art.classList.add('ice');
    const dust=make('div','regalia-dust',frame);
    for(let i=1;i<=44;i++){
      const mote=make('i','',dust);
      mote.style.cssText='left:'+i*37%100+'%;top:'+i*71%100+'%;--size:'+(2+i%5)+'px;--shift:'+(-13-i%9*3)+'vh;--drift:'+(i%9-4)*3+'vw';
    }
    const copy=make('div','regalia-script',frame);
    make('small','',copy).textContent=c.floor;
    make('span','',copy).textContent=c.title;
    make('strong','',copy).textContent=e.name;
    const ornament=make('div','',copy);
    ornament.innerHTML='<svg viewBox="0 0 400 42" fill="none" stroke="currentColor"><path d="M0 21H400M127 21Q175 20 196 5L200 0L204 5Q225 20 273 21 M142 21L188 27L200 40L212 27L258 21M174 21L200 9L226 21L200 33Z"/><path d="M200 5L204 17L222 21L204 25L200 37L196 25L178 21L196 17Z" fill="currentColor"/></svg>';
    make('i','regalia-ray',frame);
  }
  function land(){
    const c=theme(),img=picture('verdilia'),pos=locate(img);
    if(!c||!live()||!pos)return false;
    const span=Math.min(290,pos.h*.8);
    recoil(img,[{translate:'0 -28px',scale:'1.22',filter:'brightness(1.7)'},{translate:'0 7px',scale:'1.02 .94',offset:.23},{translate:'0 0',scale:'1',filter:'brightness(1)'}],590);
    effect(pos,battleDelayMs(940),t=>{
      const ctx=paintContext(),s=out(sat((t-.09)*1.5)),fade=(1-t)**1.6;
      ctx.globalCompositeOperation='lighter';
      ctx.save();ctx.translate(0,pos.h*.37);ctx.scale(1,.19);
      for(let k=0;k<3;k++)ring(0,0,span*(.18+s*(1.7-k*.32)),c.hue,6-k,fade);
      ctx.restore();
      for(let i=0;i<46;i++){
        const a=i*2.4,dx=Math.cos(a)*span*(.22+s*(.5+i%6*.24));
        const y=pos.h*.38-s*(16+i%11*13)+t*t*62;
        lance(dx,y,a+s*2,(c.ice?26:13)*fade,2+i%3,c.hue,fade);
      }
      glow(0,pos.h*.34,span*.8,c.hue,fade);
      lance(0,pos.h*.34,0,span*4,5,c.hue,fade);
    });
    return true;
  }
  function strong(move){
    return live()&&move&&((theme()&&move.name!=='雪狼の牙')||move.power>=1.3);
  }
  function charge(start,move,lead,follow){
    const c=theme(),ice=c?.ice,claw=move.name==='氷爪';
    const tint=claw||move.element==='氷'?'#92eaff':'#ff9954';
    const span=Math.min(160,start.h*.56),ms=lead+(follow?220:470);
    if(!follow){
      const shade=transient('regalia-shade',battleDelayMs(ms));
      shade.dataset.technique=move.name;
      shade.style.background='radial-gradient(ellipse '+span*1.7+'px '+span*1.4+'px at '+start.x+'px '+start.y+'px, transparent 32%, #040617b0 100%)';
      shade.animate([{opacity:0},{opacity:1,offset:.24},{opacity:.94,offset:.49},{opacity:0}],battleDelayMs(ms));
    }
    effect(start,battleDelayMs(ms),t=>{
      const ctx=paintContext();
      ctx.beginPath();
      ctx.rect(-start.x,battle.clientHeight*.083-start.y,battle.clientWidth,battle.clientHeight*.55);
      ctx.clip();
      ctx.globalCompositeOperation='lighter';
      const p=sat(t*ms/lead),s=out(sat((p-.48)*2.1)),a=Math.sin(pi*t);
      const r=span*(1.35-.6*out(p*1.4)+.66*s);
      const hue=c?.hue||tint;
      if(!follow){
        for(let j=0;j<26;j++){
          const angle=j*2.4+t*.31,x=Math.cos(angle),y=Math.sin(angle);
          const d=(1.9-(j%7)/8)*(1-p)**2+s*.9;
          lance(x*(r+span*d),y*(r+span*d),angle,4+(1-p)*span*.46,1.8,hue,a*.94);
        }
        glow(0,0,r,tint,a*.38);
        if(move.all){
          for(let i=0;i<3;i++){
            ctx.save();ctx.scale(1,.35+i*.17);
            ring(0,0,r*(.46+i*.23+s),hue,2.2,a);
            ctx.restore();
          }
          if(!ice)for(let i=0;i<42;i++){
            const x=(i*87%790)-395-t*150,y=(i*123%350)-220+t*151;
            lance(x,y,-.68,10+i%25,1.4,tint,a);
          }
        }else if(ice&&!claw){
          for(let i=0;i<6;i++){
            const angle=i*pi/3+.7*out(p)+pi/6;
            const length=r*(.18+.26*p);
            ctx.save();ctx.rotate(angle);ctx.translate(0,-r);
            lance(0,0,pi/2,length*2,length*.24,tint,a);
            stroke([-length*.24,0,0,-length,0,length], '#ecffff',1.8,a);
            glow(0,0,length*.49,tint,a);
            ctx.restore();
          }
        }else{
          for(let i=0;i<3;i++){
            const k=sat((p-.29-i*.055)*2.5);
            if(!k)continue;
            const x=(i-1)*span*.24;
            ring(x-span*.64,-span*.49,span*1.25,tint,12,a*.65,-.68,1.92*k);
            ring(x-span*.64,-span*.49,span*1.24,'#fffefa',3.4,a,-.68,1.92*k);
          }
        }
      }
      const z=sat((t*ms-lead*.8)/(ms-lead*.8));
      if(z>0){
        const rad=span*(.4+out(z)*1.9);
        ctx.scale(1,move.all ? .43 : .8);
        for(let i=0;i<2;i++)ring(0,0,rad*(1-i*.13),tint,5-i*3,(1-z)**2);
        for(let i=0;i<24;i++){
          const b=i*2.4,dist=rad*(.59+i%6*.12);
          lance(Math.cos(b)*dist,Math.sin(b)*dist,b,span*.38,2,hue,(1-z)**2);
        }
      }
    });
  }
  // Draw through the impact point only once damage is confirmed.
  function shatter(point,move){
    if(!point||!strong(move)||!theme())return;
    const claw=move.name==='氷爪',r=point.w*.54;
    effect(point,battleDelayMs(490),t=>{
      const ctx=paintContext(),s=out(t),fade=(1-t)**2;
      ctx.globalCompositeOperation='lighter';
      for(let i=0;i<(claw?3:8);i++){
        const a=claw?-.98:pi+i*pi/7;
        const k=claw?(i-1)*r*.5:0;
        const d=r*(.47+s*(.75+(i%3)*.14));
        const x=k+Math.cos(a)*d,y=Math.sin(a)*d;
        lance(x,y,a,r*(claw?3.4:1.8),claw?4:6,'#84dfff',fade);
        lance(x,y,a,r*(claw?3.1:1.4),2,'#f2ffff',fade);
      }
    });
  }
  // Capture the current frame before renderBattle drops a defeated group
  // member. Draw only that member; surviving enemies keep their own slots.
  let finalHit=null;
  const hidden=new Set();
  const restore=()=>{
    for(const img of hidden)img.classList.remove('regalia-gone');
    hidden.clear();finalHit=null;
  };
  document.addEventListener('battle:start',restore);
  document.addEventListener('battle:damage:applied',({detail:d})=>{
    if(!live()||d.side!=='enemy'||!d.ko||d.amount<=0)return;
    const e=battleState.enemy;
    if(!e||e.fieldEnemyId==='story-senior')return;
    const img=picture(String(d.targetId)),pos=locate(img);
    if(!pos||!img.naturalWidth||hidden.has(img))return;
    const last=enemyHpTotal(e)<=0;
    const c=theme(),boss=c&&(d.targetId==='verdilia'||!e.members);
    const ice=boss&&c.ice,hue=boss?c.hue:'#ffcf8b';
    const scale=Math.min(pos.w/img.naturalWidth,pos.h/img.naturalHeight);
    const w=img.naturalWidth*scale,h=img.naturalHeight*scale;
    const texture=document.createElement('canvas');
    texture.width=Math.ceil(w);texture.height=Math.ceil(h);
    const flat=texture.getContext('2d');
    if(!flat)return;
    flat.drawImage(img,0,0,w,h);
    if(last){
      finalHit={e,pos,hue,boss:!!c};
      if(c){
        const seal=transient('regalia-seal',battleDelayMs(1360));
        seal.style.setProperty('--ember',c.hue);
        make('span','',seal).textContent='討伐完了';
        seal.animate([{opacity:0,scale:'1.24',letterSpacing:'.6em'},
          {opacity:1,scale:'1',letterSpacing:'.24em',offset:.2},
          {opacity:1,offset:.85},{opacity:0,scale:'.97'}],
          {delay:battleDelayMs(365),duration:battleDelayMs(930),fill:'both'});
      }
    }
    hidden.add(img);img.classList.add('regalia-gone');
    const span=Math.min(214,Math.max(w,h)*.58);
    const duration=battleDelayMs(boss?1290:last?1040:680);
    const marker=transient('regalia-fall',duration);
    marker.style.width=Math.min(battle.clientWidth*.67,span*4)+'px';
    marker.dataset.target=String(d.targetId);
    marker.style.left=pos.x+'px';marker.style.top=pos.y+'px';
    const cols=boss?8:5,rows=boss?6:4;
    // Split the sprite into a triangulated mesh. The upper fragments lift first.
    const grid=(x,y)=>[(x+(x&&x<cols ? .22*Math.sin(x*39+y*17):0))*w/cols-w/2,
      (y+(y&&y<rows ? .23*Math.cos(x*7+y*23):0))*h/rows-h/2];
    // Cache the clipped triangles in an atlas. Each frame only needs
    // a transform and a small blit per fragment, even on a software canvas.
    const pieces=[],atlas=document.createElement('canvas');
    const cellW=Math.ceil(1.5*w/cols)+3,cellH=Math.ceil(1.5*h/rows)+3;
    atlas.width=cols*cellW;atlas.height=2*rows*cellH;
    const sheet=atlas.getContext('2d');
    if(!sheet){img.classList.remove('regalia-gone');finalHit=null;return}

    for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){
      const a=grid(i,j),b=grid(i+1,j),u=grid(i+1,j+1),v=grid(i,j+1);
      for(const tri of [[a,b,u],[u,v,a]]){
        const x=(a[0]+u[0])/2,y=(a[1]+u[1])/2,k=pieces.length;
        const poly=new Path2D();
        poly.moveTo(...tri[0]);poly.lineTo(...tri[1]);poly.lineTo(...tri[2]);poly.closePath();
        const sx=i*cellW,sy=(2*j+k%2)*cellH;
        const left=Math.floor(Math.min(...tri.map(z=>z[0])))-1;
        const top=Math.floor(Math.min(...tri.map(z=>z[1])))-1;
        sheet.save();
        sheet.translate(sx-left,sy-top);
        sheet.clip(poly);sheet.drawImage(texture,-w/2,-h/2);sheet.restore();
        pieces.push({sx,sy,left,top,x,y,delay:.08+.15*(.5+y/h)+.05*Math.cos(k*13),spin:Math.sin(k*25)});
      }
    }
    effect(pos,duration,t=>{
      const ctx=paintContext();
      if(t<.08)ctx.drawImage(texture,-w/2,-h/2);
      else for(const {sx,sy,left,top,x,y,delay,spin} of pieces){
        const u=sat((t-delay)*1.48),f=u*u;
        if(u>=1)continue;
        ctx.save();
        ctx.translate(x+u*(x*.66+spin*span*.46),y+u*y*.4-span*(u*.67+(ice?-1.16:.54)*f));
        ctx.rotate(spin*f*2.7);ctx.scale(1-f,1-f);
        ctx.globalAlpha=1-u**1.6;
        ctx.drawImage(atlas,sx,sy,cellW,cellH,left-x,top-y,cellW,cellH);
        ctx.restore();
      }
      ctx.globalCompositeOperation='lighter';
      const f=out(sat(t*1.7)),fade=1-t;
      glow(0,0,span*(.4+.78*f),hue,fade**2);
      lance(0,0,-.11,span*4,span*.07*fade,hue,fade**3);
      for(let i=0;i<(boss?86:32);i++){
        const b=i*2.4,rad=span*(.06+f*(.4+i%13*.092));
        const x=Math.cos(b)*rad,y=Math.sin(b)*rad*.68+span*(ice ? .66 : -.82)*t*t;
        lance(x,y,b+t*2,(ice?28:13)*fade,1+i%4,i%4?hue:'#ffffee',fade);
        if(i%5===0)glow(x,y,9,hue,fade*.9);
      }
    });
  });
  function finish(enemy){
    if(!live()||!finalHit||finalHit.e!==enemy)return false;
    const {pos,hue,boss}=finalHit;
    finalHit=null;
    effect(pos,battleDelayMs(610),t=>{
      const ctx=paintContext(),k=out(t),fade=1-t;
      ctx.globalCompositeOperation='lighter';
      glow(0,0,94*fade+4,hue,.8*fade);
      for(let j=0;j<4;j++)lance(0,0,j*pi/4,fade*(j%2?85:225),5*fade,hue,fade);
      if(boss)for(let i=0;i<26;i++){
        const b=2.4*i,r=26+k*(62+i%5*31);
        lance(Math.cos(b)*r,Math.sin(b)*r*.63-t*60,b+2*t,13*fade,2,hue,fade);
      }
      ring(0,0,k*(boss?180:80),hue,2,fade*.65);
    });
    return true;
  }
  return {curtain,introduce,land,strong,charge,shatter,finish};
}
