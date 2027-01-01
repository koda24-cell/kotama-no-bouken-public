/* Battle presentation. Only the existing action, hit and union clocks set the timing.
   No added awaits, random rolls or writes to actors, actions or save data. */
let battleDirection, battleRegalia;
function installBattleArts({battle,party,enabled,motion,make,place,transient,findMember}) {
  const voices={
    kotama:     ['#8fe7ff','bolt',  'M24 2L28 18L46 24L28 28L24 46L20 28L2 24L20 18Z M13 13L35 35M35 13L13 35'],
    knight:     ['#8acbff','shield','M24 4Q32 11 42 10Q43 34 24 44Q5 34 6 10Q16 11 24 4ZM24 10V38M12 18H36'],
    warrior:    ['#ffac68','fist',  'M4 19L12 10L31 29L24 37ZM16 14L24 6L44 26L36 34ZM9 25L5 34L14 43L23 37M33 16L42 8'],
    healer:     ['#8deaca','bloom', 'M24 44Q4 34 4 18Q24 20 24 44Q44 34 44 18Q24 20 24 44M24 4Q11 20 24 29Q37 20 24 4Z'],
    mage:       ['#ff9966','fire',  'M25 3Q27 14 14 21L13 14Q-2 38 24 44Q46 42 39 15L34 23Q35 12 25 3ZM24 23Q11 38 24 42Q37 39 24 23Z'],
    samurai:    ['#ff91a6','draw',  'M5 40Q25 29 42 4Q34 32 5 40ZM15 23L29 37M5 44L18 33M28 8L5 29'],
    assassin:   ['#bf9aff','shade', 'M26 3A21 21 0 1 0 44 31Q14 35 26 3ZM34 7L36 16L43 18L36 20L34 28L32 20L25 18L32 16Z'],
    gunner:     ['#ffdb81','shot',  'M24 7A17 17 0 1 1 23.99 7M24 1V15M24 33V47M1 24H15M33 24H47M24 19L29 24L24 29L19 24Z'],
    highlander: ['#86e6df','lance', 'M24 2L33 23L24 19L15 23ZM24 10V46M10 23L24 32L38 23M14 32L24 39L34 32'],
    princess:   ['#ffc4db','crown', 'M4 12L15 22L24 6L33 22L44 12L38 34H10ZM11 40H37M24 20L28 25L24 30L20 25Z'],
    reaper:     ['#ce9bff','reap',  'M3 31Q4 1 42 10Q17 15 3 31ZM30 4L18 44M24 26Q31 36 42 28L30 40Z']
  };
  const spark='M0 -13Q1 -1 8 0Q1 1 0 13Q-1 1 -8 0Q-1 -1 0 -13';
  const emblem=key=>'<svg viewBox="0 0 48 48" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round" stroke-linecap="round"><path pathLength="1" d="'+voices[key][2]+'"/></svg>';
  function styleOf(a){
    const [ink,form]=voices[a.actorId];
    const special=a.kind==='union';
    const spell=a.kind==='magic'||a.kind==='sp';
    let mark=form, color=ink;
    if(spell){
      if(a.element==='氷'||/freeze|frost/.test(a.skillId)){color='#94eaff';mark='ice'}
      else if(a.element==='雷'||/lightning|thunder/.test(a.skillId)){color='#dec5ff';mark='storm'}
      else if(a.element==='炎'||/fire|flame/.test(a.skillId)){color='#ff9450';mark='fire'}
      if(a.actorId==='gunner')mark='shot';
    }else if(!special&&['bolt','fire','bloom','crown'].includes(form))mark='sweep';
    if(a.actorId==='kotama'&&spell)mark='bolt';
    return {id:a.actorId,mark,color,special,spell};
  }
  const animate=(el,frames,ms,delay=0,easing='linear')=>el?.animate(frames,{
    duration:battleDelayMs(ms),delay:battleDelayMs(delay),fill:'both',easing
  });
  function identify(caption,d){
    if(d.side!=='party'||!voices[d.actorId])return;
    const art=styleOf(d);
    caption.style.setProperty('--bt-color',art.color);
    const crest=make('div','art-sigil',caption);
    crest.innerHTML=emblem(art.id);
    if(motion())animate(crest.querySelector('path'),[{strokeDasharray:'0 1'},{strokeDasharray:'1 0'}],400);
  }
  const circle=(r,dash,alpha)=>`<circle r="${r}" stroke-dasharray="${dash}" opacity="${alpha}"/>`;
  function astrolabe(){
    let ticks='';
    for(let i=0;i<48;i++){
      const big=i%6===0;
      ticks+=`<g transform="rotate(${i*7.5})"><path d="M0 -177V${big?-202:-184}"/>${big?'<path fill="currentColor" transform="translate(0 -192)" d="'+spark+'"/>':''}</g>`;
    }
    return `<svg viewBox="-220 -220 440 440" fill="none" stroke="currentColor" stroke-width=".75" aria-hidden="true">
      ${circle(209,'1 4',.8)}${circle(192,'140 11',.9)}${circle(175,'none',.7)}${circle(169,'2 4',.7)}${circle(130,'none',.46)}
      <path d="M0 -175L152 87L-152 87ZM0 175L152 -87L-152 -87Z" opacity=".44"/>${ticks}</svg>`;
  }
  // Orbit behind the party; long exposure strokes stop short of the face.
  function corona(backdrop,group,layer,color,paired){
    const tracks=make('div','art-corona',backdrop.parentElement);
    group.before(tracks);
    const arc=(r,a,b)=>{
      const xy=t=>[r*Math.cos(t),r*Math.sin(t)].join(' ');
      return 'M'+xy(a)+'A'+r+' '+r+' 0 0 1 '+xy(b);
    };
    const tracksSvg=[];
    for(let j=0;j<7;j++){
      const r=154+(j%3)*23;
      const angle=.79+j*2.43;
      tracksSvg.push('<path pathLength="1" d="'+arc(r,angle,angle+2.56)+'"/>');
    }
    tracks.innerHTML='<svg viewBox="-215 -215 430 430" fill="none" stroke="currentColor">'+tracksSvg.join('')+'</svg>';
    for(const [j,line] of [...tracks.querySelectorAll('path')].entries()){
      line.style.stroke=j%3===0?'#fff2c4':color;
      line.style.strokeWidth=j%3===0?1.6:3.2;
      animate(line,[
        {strokeDasharray:'0 1',strokeDashoffset:'0',opacity:0},
        {strokeDasharray:'.64 1',strokeDashoffset:'-.1',opacity:1,offset:.37},
        {strokeDasharray:'.36 1',strokeDashoffset:'-.58',opacity:.84,offset:.7},
        {strokeDasharray:'0 1',strokeDashoffset:'-1',opacity:0}
      ],1080,j*42);
    }
    animate(tracks,[{rotate:'-72deg',scale:'.64'},{rotate:'-10deg',scale:'1',offset:.61},{rotate:'24deg',scale:'1.3'}],1300);
    const stream=make('div','art-stream',layer);
    // A little parallax at the near edge of the lens. The distant field
    // accelerates towards the same exit as the foreground facets.
    for(let i=0;i<16;i++){
      const gem=make('i','',stream);
      const pos=(i*11%17)/17, far=i%3===0;
      gem.style.left=(pos*104-2)+'%';
      gem.style.top=(i%2===0?10+pos*8:92-pos*11)+'%';
      gem.style.color=far?'#ffdea4':color;
      const dx=(pos-.35)*20,dy=i%2===0?-16:18;
      animate(gem,[
        {translate:'-8vw 0',rotate:'-20deg',scale:'.36',opacity:0},
        {translate:'0 0',rotate:'17deg',scale:far?'.57':'1',opacity:far?.91:.55,offset:.48},
        {translate:dx+'vw '+dy+'vh',rotate:'110deg',scale:'2',opacity:0}
      ],1090+(i%4)*72,i*109%288);
    }
    const slash=make('div','art-breakline',layer);
    for(const sign of paired?[-1,1]:[1]){
      const strip=make('i','',slash);
      strip.style.rotate=(sign===1?'-11':'13')+'deg';
      strip.style.color=sign===1?color:'#9debff';
      animate(strip,[{scale:'0 .35',opacity:0,translate:'35% 0'},
        {scale:'1 .72',opacity:1,translate:'0 0',offset:.39},
        {scale:'1.1 1.2',opacity:.9,translate:'-4% 0',offset:.69},
        {scale:'1.14 3',opacity:0,translate:'-21% 0'}],348,1090+(sign<0?55:0));
    }
  }

  // A directional release connects the cinematic to the arena. Bound all
  // veiling and speed lines to the arena so the meters stay at full contrast.
  function releaseWave(mark,color,friendly){
    const arena=battle.querySelector('.battle-arena');
    const p=locate(arena);
    if(!p)return;
    const horizon=p.h*.14;
    effect(p,battleDelayMs(790),t=>{
      const a=Math.sin(pi*t),s=out(t),w=p.w;
      ctx.beginPath();ctx.rect(-w/2,-p.h*.5+58,w,p.h-58);ctx.clip();
      const bg=ctx.createRadialGradient(0,horizon,0,0,horizon,w*.5);
      bg.addColorStop(0,'#00061e00');bg.addColorStop(.74,'#03051e');bg.addColorStop(1,'#030412');
      ctx.globalAlpha=.62*(1-t*t);ctx.fillStyle=bg;ctx.fillRect(-w/2,-p.h/2,w,p.h);
      ctx.globalCompositeOperation='lighter';
      for(let i=0;i<29;i++){
        const dir=i%2?1:-1;
        const y=((i*19%29)/29-.5)*p.h,dist=(i%7)*.027;
        const x=dir*w*(.61-.35*s+dist);
        const angle=friendly?pi*.52:(mark==='draw'?-.16:Math.atan2(y-horizon,x));
        lance(friendly?x*.84:x,y+(friendly?(s-.5)*180:0),angle,w*(.14+.024*(i%7)),i%5===0?2.9:.85,i%4?color:'#fff3c1',a*(i%5===0?.78:.49));
      }
      if(friendly){
        ctx.translate(0,p.h*.5);ctx.scale(1,.36);
        crest(0,0,w*(.08+.47*s),color,t*.78);
      }else{
        const u=sat(t*1.7);
        lance((.76-u)*w,horizon,-.087,w*.98,6,color,Math.sin(pi*u));
        glow((.76-u)*w,horizon,w*.064,color,Math.sin(pi*u));
      }
    });
  }
  function finale(p,{color,mark},radius,repeat){
    const span=repeat?450:810;
    const angle=mark==='draw'?-.17:mark==='shot'?-.1:mark==='lance'?.36:mark==='fire'?-1.07:-.69;
    const surfaceHeight=battle.querySelector('.battle-arena')?.getBoundingClientRect().bottom-battle.getBoundingClientRect().top;
    effect(p,battleDelayMs(span),t=>{
      const s=out(t*1.52),fade=1-t,bloom=sat(1-3*t);
      ctx.beginPath();ctx.rect(-p.x,58-p.y,battle.clientWidth,surfaceHeight-p.y-58);ctx.clip();
      ctx.globalCompositeOperation='lighter';
      const r=radius*(repeat?1:1.43);
      if(!repeat){
        // Impact core and asymmetric anamorphic flare, with a hollow centre
        // once the amount has appeared.
        const a=bloom*bloom;
        glow(0,0,r*1.16,color,.86*a);
        lance(0,0,angle,r*5,8,color,bloom);
        lance(0,0,angle+pi*.5,r*1.85,3,'#fff8cf',bloom);
        ctx.save();
        ctx.rotate(angle+.34);ctx.scale(1,.45);
        ring(0,0,r*(.24+1.47*s),color,4*fade,.9*fade**2);
        ring(0,0,r*(.22+1.37*s),'#ffefa6',1,fade**2);
        ctx.restore();
      }
      for(let j=0;j<(repeat?14:30);j++){
        const u=sat((t-j%6*.018)*1.22);
        if(u<=0||u>=1)continue;
        const theta=angle+j*2.4;
        const dist=r*(.39+out(u)*(.44+j%8*.16));
        const x=Math.cos(theta)*dist,y=Math.sin(theta)*dist+u*u*r*.57;
        const len=(.1+j%3*.07)*r*(1-u);
        lance(x,y,theta+u*u*3,len,len*(j%3?.19:.065),j%3?color:'#fff2cd',Math.sin(pi*Math.sqrt(u))*.9);
      }
    });
  }

  let lastUnion=null;
  document.addEventListener('battle:action:end',()=>{lastUnion=null});
  let scene=null;
  function endScene(){
    if(scene){document.getElementById('union-cutin-layer')?.classList.remove('arts-running');scene.remove();scene=null;}
  }
  function reveal(d){
    const host=document.getElementById('union-cutin-layer');
    if(!enabled()||!host?.classList.contains('is-active')||!voices[d.actorId])return;
    endScene();
    const moving=motion(), slow='cubic-bezier(.13,.78,.19,1)';
    const layer=scene=make('div','art-cinema',host);
    const cast=d.participantIds.map(id=>getCharacter(id)).filter(Boolean);
    layer.style.setProperty('--hue',voices[d.actorId][0]);
    layer.dataset.voice=d.actorId;
    const backdrop=make('div','art-sky',layer);
    const ring=make('div','art-wheel',layer);ring.innerHTML=astrolabe();
    const orbit=make('div','art-axis',layer);orbit.innerHTML=astrolabe();
    const group=make('div','art-cast',layer);
    if(cast.length>1)group.classList.add('art-pair');
    for(const [i,c] of cast.entries()){
      const fig=make('div','art-figure',group);
      fig.dataset.hero=c.id;
      fig.innerHTML=getCharacterImage(c);
      const img=fig.querySelector('img');if(img)img.loading='eager';
      if(moving)animate(fig,[{translate:(i?'12%':'-15%')+' 3%',scale:'.88',opacity:0},
        {translate:'0 0',scale:'1',opacity:1,offset:.29},{scale:'1.045',translate:'1% 0',opacity:1,offset:.88},
        {scale:'1.09',translate:'2% 0',opacity:1}],1230,i*80);
    }
    const title=make('div','art-verse',layer);
    const seal=make('div','art-seal',title);seal.innerHTML=emblem(d.actorId);
    const label=make('div','art-union',title);label.textContent='UNION  SKILL';
    const line=make('div','art-rule',title);
    const name=make('strong','',title);
    name.textContent=d.skillName;
    const heroes=make('span','',title);heroes.textContent=cast.map(c=>c.name).join('　×　');
    const mote=make('div','art-dust',layer);
    host.classList.add('arts-running');
    if(!moving)return;
    corona(backdrop,group,layer,voices[d.actorId][0],cast.length>1);
    animate(layer,[{clipPath:'polygon(0 61%,100% 39%,100% 39%,0 61%)'},
      {clipPath:'polygon(0 10%,100% 1%,100% 90%,0 99%)'}],330,0,slow);
    animate(backdrop,[{scale:'1.12',opacity:.5},{scale:'1',opacity:1}],1240);
    animate(ring,[{rotate:'-39deg',scale:'.68'},{rotate:'-9deg',scale:'.99',offset:.38},{rotate:'7deg',scale:'1.07'}],1440);
    animate(orbit,[{rotate:'13deg'},{rotate:'-20deg'}],1460);
    animate(seal.querySelector('path'),[{strokeDasharray:'0 1'},{strokeDasharray:'1 0'}],530,95);
    animate(line,[{scale:'0 1'},{scale:'1 1'}],560,115,slow);
    animate(name,[{translate:'7% 0',clipPath:'inset(0 100% 0 0)'},{translate:'0 0',clipPath:'inset(0 0% 0 0)'}],395,145,slow);
    animate(heroes,[{opacity:0,translate:'0 10px'},{opacity:1,translate:'0 0'}],220,285);
    for(let i=0;i<32;i++){
      const star=make('i','',mote);
      star.style.left=(i*37%100)+'%';star.style.top=(i*71%91+5)+'%';
      animate(star,[{scale:'.1',opacity:0,translate:'-40px 15px'},{opacity:.85,scale:i%5?'.48':'1',offset:.55},
        {scale:'.1',opacity:0,translate:'80px -34px'}],680+(i%4)*92,i*131%710);
    }
    const ray=make('div','art-flare',layer);
    animate(ray,[{opacity:0,scale:'0 .2'},{opacity:.93,scale:'1 .6',offset:.48},{opacity:0,scale:'1.15 2'}],360,1020);
    animate(layer,[{clipPath:'polygon(0 10%,100% 1%,100% 90%,0 99%)',opacity:1},
      {clipPath:'polygon(0 53%,100% 47%,100% 47%,0 53%)',opacity:.04}],250,1340,'ease-in').effect.updateTiming({fill:'forwards'});
  }
  document.addEventListener('battle:union:start',({detail})=>queueMicrotask(()=>reveal(detail)));
  document.addEventListener('battle:union:end',endScene);
  // One short-lived transparent surface per battle. The particles are analytic
  // functions of elapsed time, so a dropped frame cannot prolong a flash.
  let surface,ctx,frame,origin;
  const effects=[],recoils=new Map();
  const pi=Math.PI, tau=2*pi;
  const sat=t=>Math.min(1,Math.max(0,t)),out=t=>1-(1-sat(t))**3;
  function release(){
    if(frame)cancelAnimationFrame(frame);
    frame=0;effects.length=0;surface?.remove();surface=null;ctx=null;
  }
  function clear(){
    lastUnion=null;endScene();release();unmark();battleDirection?.reset();
    for(const a of recoils.values())a.cancel();
    recoils.clear();
  }
  function locate(node){
    const box=node?.getBoundingClientRect();
    if(!box?.width||!box.height)return null;
    const base=battle.getBoundingClientRect();
    return {x:(box.x+box.width/2-base.x)*battle.offsetWidth/base.width-battle.clientLeft,
      y:(box.y+box.height/2-base.y)*battle.offsetHeight/base.height-battle.clientTop,
      w:box.width,h:box.height};
  }
  function effect(point,ms,draw){
    if(!point||!ms||!enabled()||!motion())return;
    if(!surface){
      surface=make('canvas','art-air',battle);
      const density=Math.min(devicePixelRatio,1.5,1920/Math.max(1,battle.clientWidth));
      surface.width=Math.round(battle.clientWidth*density);
      surface.height=Math.round(battle.clientHeight*density);
      ctx=surface.getContext('2d');
      if(!ctx){release();return}
      ctx.scale(density,density);
      origin=performance.now();
    }
    if(effects.length>=15)effects.shift();
    effects.push({point,start:performance.now()-origin,ms,draw});
    if(!frame)frame=requestAnimationFrame(paint);
  }
  function paint(now){
    frame=0;
    if(!enabled()||!motion()){release();return}
    ctx.clearRect(0,0,surface.width*3,surface.height*3);
    for(let i=effects.length-1;i>=0;i--){
      const e=effects[i],t=Math.max(0,(now-origin-e.start)/e.ms);
      if(t>=1){effects.splice(i,1);continue}
      ctx.save();ctx.translate(e.point.x,e.point.y);
      e.draw(t);
      ctx.restore();
    }
    if(effects.length)frame=requestAnimationFrame(paint);else release();
  }
  window.addEventListener('resize',release);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)release()});
  function stroke(points,color,width,alpha){
    ctx.globalAlpha=sat(alpha);ctx.strokeStyle=color;ctx.lineWidth=width;
    ctx.beginPath();ctx.moveTo(points[0],points[1]);
    for(let j=2;j<points.length;j+=2)ctx.lineTo(points[j],points[j+1]);
    ctx.stroke();
  }
  function glow(x,y,r,color,alpha){
    const g=ctx.createRadialGradient(x,y,0,x,y,r);
    g.addColorStop(0,'#ffffeb');g.addColorStop(.14,color);g.addColorStop(1,color+'00');
    ctx.globalAlpha=sat(alpha);ctx.fillStyle=g;ctx.fillRect(x-r,y-r,r*2,r*2);
  }
  function ring(x,y,r,color,width,alpha,start=0,length=tau){
    ctx.beginPath();ctx.arc(x,y,Math.max(.1,r),start,start+length);
    ctx.globalAlpha=sat(alpha);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
  }
  function lance(x,y,angle,length,width,color,alpha){
    ctx.save();ctx.translate(x,y);ctx.rotate(angle);
    ctx.beginPath();ctx.moveTo(-length*.48,0);ctx.lineTo(0,width);ctx.lineTo(length*.52,0);ctx.lineTo(0,-width);
    ctx.fillStyle=color;ctx.globalAlpha=sat(alpha);ctx.fill();ctx.restore();
  }
  function crest(x,y,r,hue,t){
    ring(x,y,r,hue,1,.75);
    for(let i=0;i<4;i++){
      const a=t+i*pi/2;
      ring(x,y,r*1.12,hue,2,.78,a+.1,1.18);
      lance(x+r*Math.cos(a),y+r*Math.sin(a),a,r*.57,r*.067,'#fff6c8',1);
    }
  }
  function recoil(el,frames,time){
    if(!el)return;
    recoils.get(el)?.cancel();
    const a=el.animate(frames,{duration:battleDelayMs(time),easing:'linear'});
    recoils.set(el,a);
    a.oncancel=a.onfinish=()=>{if(recoils.get(el)===a)recoils.delete(el)};
  }
  function prepare(d,hero){
    if(!voices[d.actorId]||!['normal','magic','sp','union'].includes(d.kind))return false;
    if(d.kind==='union')return true;
    const {mark,color,id,spell}=styleOf(d);
    const ranged=['bolt','fire','ice','storm','shot','bloom','crown'].includes(mark);
    const heavy=['fist','lance','shield'].includes(mark);
    const from=locate(hero);
    if(from&&spell){
      from.x-=from.w*.18;
      effect(from,battleDelayMs(480),t=>{
        ctx.globalCompositeOperation='lighter';
        const r=from.h*.24*(1-out(t)*.83);
        const a=Math.sin(pi*t);
        for(let j=0;j<12;j++){
          const b=(j*2.4+t*2),s=r*(j%4*.26+1);
          lance(s*Math.cos(b),s*Math.sin(b),b+.25,22,1.8,color,a);
        }
        glow(0,0,45,color,.58*a);
      });
    }
    recoil(hero,[{translate:'0 0'},{translate:(heavy?19:10)+'px 3px',offset:.32},
      {translate:(ranged?-4:heavy?-31:-18)+'px -3px',offset:.48},
      {translate:(ranged?-3:-12)+'px 0',offset:.69},{translate:'0 0'}],heavy?460:380);
    if(spell&&['healer','princess','knight'].includes(id)){
      const card=findMember(id);
      if(card)ward(card,color,id,false);
    }
    return true;
  }
  // Use the native sprite's actual time to peak (including fast hits). Never
  // predict that an attack will land. Only damage:applied can start a burst.
  document.addEventListener('battle:vfx:launch',({detail:d})=>{
    const a=d.action;
    if(!enabled()||!motion()||a?.side!=='party'||!voices[a.actorId])return;
    const point=locate(d.targetVisual);
    if(!point)return;
    const art=styleOf(a);
    d.fx.classList.add('art-native');
    const source=locate(battle.querySelector('.battle-preview-hero'));
    const dx=(source?.x??point.x+280)-point.x,dy=(source?.y??point.y)-point.y;
    flight(art,point,d.peak,dx,dy);
  });
  function flight({mark,color,special},point,ms,dx,dy){
    const size=Math.max(36,Math.min(96,point.h*.47));
    effect(point,ms,t=>{
      ctx.globalCompositeOperation='lighter';
      const u=t*t,scale=special?1.5:1;
      if(['bolt','shot','lance'].includes(mark)){
        const x=dx*(1-u),y=dy*(1-u)-(mark==='bolt'?Math.sin(pi*t)*40:0);
        const angle=Math.atan2(dy+(mark==='bolt'?Math.cos(pi*t)*65:0),dx);
        const length=Math.max(30,Math.min(216,t*230))*scale;
        lance(x+Math.cos(angle)*length*.41,y+Math.sin(angle)*length*.41,angle,length,6*scale,color,.72);
        lance(x,y,angle,length*.46,2.4,'#fffdee',1);
        glow(x,y,35*scale,color,.8);
        if(mark!=='lance')crest(0,0,size*(1.7-u*.98),color,t*1.4);
      }else if(['fire','ice','storm','bloom'].includes(mark)){
        ctx.save();ctx.scale(1,.32);crest(0,size*2,size*(.45+out(t)*.8),color,t*2);ctx.restore();
        const y=-Math.min(point.y*.81,210)*(1-u);
        if(mark==='fire'){
          const x=-y*.52;
          lance(x+28,y-55,-1.1,152,13*scale,color,.84);
          glow(x,y,46*scale,color,.94);
        }else for(let i=-1;i<=1;i++)lance(i*26,y,pi/2,111,mark==='ice'?7:2,color,.75);
      }else{
        const a=mark==='draw'?-.11:mark==='fist'?.28:-.71;
        const x=(1-u)*size*1.32;
        glow(x*Math.cos(a),x*Math.sin(a),size*.5,color,.9*t);
        lance(0,0,a,size*3*t,1.5,color,.58);
      }
    });
  }
  // A short, almost stationary beat immediately after contact gives heavy
  // weapons weight. It affects the struck portrait only, not simulation time.
  function contact(d,target,size){
    const a=d.action;
    if(battleState._followResolving||!a||a.side!=='party'||!voices[a.actorId]||!['normal','magic','union','sp'].includes(a.kind))return false;
    const p=locate(target);
    if(!p)return false;
    const art=styleOf(a),{mark,color,special,spell}=art;
    const heavy=special||['fist','lance','shield'].includes(mark);
    const radius=Math.max(56,Math.min(size*.64,battle.clientHeight*.18))*(special?1.4:spell?1.16:1);
    const time=special?875:heavy||spell?670:515;
    const weight=special?17:heavy?14:spell?10:8;
    const tail=transient('bt-cut art-impact',battleDelayMs(time));
    tail.dataset.voice=mark;place(tail,target);tail.style.width=radius*2.15+'px';tail.style.color=color;
    animate(tail,[{opacity:0,scale:'.46'},{opacity:.7,scale:'.8',offset:.09},{opacity:0,scale:'1.3',offset:.5},{opacity:0}],time);
    recoil(target,[
      {translate:'0 0',scale:'1',filter:'brightness(1)'},
      {translate:(-weight*.33)+'px 0',scale:heavy?'1.11 .88':'1.04 .97',filter:'brightness(2) saturate(.65)',offset:.065},
      {translate:(-weight*.36)+'px 0',scale:heavy?'1.11 .88':'1.04 .97',filter:'brightness(1.72)',offset:heavy?.23:.15},
      {translate:-weight+'px -5px',scale:'.97 1.045',filter:'brightness(1.05)',offset:.38},
      {translate:'2px 1px',scale:'1.02 .99',filter:'brightness(1)',offset:.69},
      {translate:'0 0',scale:'1',filter:'brightness(1)'}
    ],heavy?440:320);
    if(special){
      finale(p,art,radius,lastUnion===a);
      lastUnion=a;
    }
    effect(p,battleDelayMs(time),t=>burst(t,art,radius));
    return true;
  }
  function burst(t,art,r){
    const {mark,color,special,spell}=art;
    const strength=special?1.4:spell?1.1:1;
    const s=out(t*1.8),fade=1-t,flash=1-sat(t*3.6);
    ctx.globalCompositeOperation='lighter';
    glow(0,0,r*(.52+.35*s),color,.65*flash);
    // Tapered ribbons are swept between the current and previous blade positions.
    function cut(bend,angle,u,width=1,tint=color){
      if(u<=0||u>=1)return;
      const head=out(u*2.4),tail=sat(u*1.55-.36)**1.3;
      const reach=r*(special?1.93:1.55);
      ctx.save();ctx.rotate(angle);
      for(const [w,c,alpha] of [[.16,tint,.28],[.075,tint,.85],[.024,'#fffdee',1]]){
        ctx.beginPath();
        for(let j=0;j<=32;j++){
          const v=tail+(head-tail)*j/32,x=(.5-v)*reach*2;
          const y=bend*r*((v-.5)*3)**2;
          if(j===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);
        }
        for(let j=32;j>=0;j--){
          const v=tail+(head-tail)*j/32,x=(.5-v)*reach*2;
          ctx.lineTo(x,bend*r*((v-.5)*3)**2+Math.sin(pi*j/32)*w*r*width*(1-u));
        }
        ctx.globalAlpha=alpha*(1-u*u);ctx.fillStyle=c;ctx.fill();
      }
      ctx.restore();
    }
    function fracture(angle,rays){
      for(let k=0;k<rays;k++){
        const a=angle+k*tau/rays,points=[0,0];
        for(let i=1;i<=7;i++){
          const scale=r*(.1+i*.2)*s,b=a+.21*Math.sin(i*27+k*13);
          points.push(scale*Math.cos(b),scale*Math.sin(b));
        }
        stroke(points,color,5,flash*.5);stroke(points,'#fffcea',1.65,fade**3);
      }
    }
    switch(mark){
      case 'shade':
        for(let j=0;j<(special?5:3);j++)cut(.09,(j%2?-.72:.72)+j*.24,t*1.45-j*.115,.85);
        break;
      case 'reap':
        for(let j=0;j<2;j++){
          ctx.save();ctx.rotate(-t*2+j*pi);
          ring(0,0,r*(.5+.56*s),color,6*fade,.97*fade,.25,2.4*s);
          ring(0,0,r*(.52+.56*s),'#fff2ff',1,fade,.4,2.2*s);
          ctx.restore();
        }
        cut(.31,-.64,t*1.24,1.8);
        break;
      case 'sweep':case 'draw':
        cut(mark==='draw'?.025:-.15,mark==='draw'?-.17:-.65,t*1.3,1.1);
        if(special)cut(-.021,-.17,t*1.25-.19,.65,'#fff4cd');
        break;
      case 'fist':case 'shield':
        if(special){cut(.06,.83,t*1.7);cut(-.06,-.83,t*1.7-.09,1.05,'#9de4ff')}
        for(let j=0;j<3;j++)ring(0,0,r*(.17+(.68+j*.25)*s),color,(j===0?6:2)*fade,fade**2);
        fracture(.21,7);
        break;
      case 'ice':
        for(let j=-2;j<=2;j++){
          const angle=j*.28-Math.PI/2,len=r*(1.38-Math.abs(j)*.23)*s;
          const x=Math.cos(angle)*len*.44,y=Math.sin(angle)*len*.44+r*.23;
          lance(x,y,angle,len,r*.107,color,.85*fade);
          lance(x+2,y,angle,len,r*.033,'#fff',.91*fade);
        }
        break;
      case 'storm':case 'bolt':
        fracture(-pi*.5,mark==='storm'?6:4);
        ctx.save();ctx.globalAlpha=fade;
        if(special||mark==='storm'){
          const path=[0,-r*1.86,16,-r*.99,-18,-r*.67,0,0];
          stroke(path,color,11,flash*.6);stroke(path,'#fffbd7',3,fade**2);
        }
        ctx.restore();
        if(mark==='bolt'){
          ctx.save();ctx.scale(.58,1);ctx.rotate(t);ring(0,0,r*s,color,2,fade);ctx.restore();
          lance(0,0,-.14,r*3.5,4*fade,'#cfffff',fade**2);
        }
        break;
      case 'fire':
        for(let j=0;j<9;j++){
          const a=j*2.399+.4,v=r*(.18+.07*(j%5))*s;
          const x=v*Math.cos(a),y=v*Math.sin(a)-t*r*(.6+j*.06);
          glow(x,y,r*(.27+.18*fade),j%2?'#ff641e':'#ffb439',.67*fade**2);
          lance(x,y,-1.23+j*.21,r*fade,7*fade,'#ff642e',fade*.7);
        }
        ctx.save();ctx.scale(1,.27);ring(0,r*.36,r*1.55*s,color,5*fade,fade);ctx.restore();
        break;
      case 'lance':case 'shot':
        for(let j=0;j<(mark==='lance'?1:special?5:2);j++){
          const u=t*1.65-j*.15;
          if(u<0||u>=1)continue;
          const a=mark==='lance'?.36:(j-1)*.19;
          lance(0,0,a,r*3.5,(1-u)*7,color,(1-u)**2);
          lance(0,0,a,r*3.9,(1-u)*2,'#fffce9',1-u);
        }
        ctx.save();ctx.scale(mark==='shot'?1:.35,1);
        ring(0,0,r*s*.87,color,3*fade,fade*fade);ctx.restore();
        break;
      default:cut(-.1,-.47,t);
    }
    // Ballistic fragments. Index-based variation never touches combat RNG.
    const count=special?38:spell?24:16;
    for(let i=0;i<count;i++){
      const a=i*2.39996,part=sat(t*(1+i%3*.25)),v=(.32+(i*17%19)*.053)*r*strength;
      const x=Math.cos(a)*v*out(part),y=Math.sin(a)*v*out(part)+part*part*r*(mark==='fire'?-.85:.67);
      const len=(2+(i%5)*r*.07)*(1-part)+1;
      lance(x,y,a+part*part,len,Math.max(1,len*.07),i%3===0?'#fff7c4':color,(1-part)**1.65);
    }
  }
  function ward(card,color,id,full){
    const p=locate(card.querySelector('.battle-portrait')||card);
    if(!p)return;
    const span=battleDelayMs(full?940:610);
    const rune=transient('art-ward',span);
    rune.style.left=(p.x-p.w*.32)+'px';
    rune.style.top=(p.y-p.h*.14)+'px';
    rune.style.color=color;
    rune.dataset.voice=id;
    rune.innerHTML=emblem(id);
    animate(rune,[{opacity:0,translate:'0 4px'},{opacity:1,translate:'0 -12px',offset:.25},{opacity:.87,translate:'0 -17px',offset:.64},{opacity:0,translate:'0 -21px'}],full?940:610);
    effect(p,span,t=>{
      const r=p.w*.59,alpha=Math.sin(pi*t);
      ctx.globalCompositeOperation='lighter';
      ring(0,0,r*(.74+.38*out(t)),color,1.6,alpha);
      for(let i=0;i<9;i++){
        const a=t*1.54+i*tau/9,dist=r*(1.16+.23*Math.sin(i*1.7));
        const x=Math.cos(a)*dist,y=Math.sin(a)*dist-46*t*t;
        lance(x,y,id==='healer'?pi/2:a,14,1.9,color,alpha);
        if(id==='healer')lance(x,y,0,9,1.4,'#fff6d9',alpha);
      }
    });
  }
  // The existing cut-in is followed by a 180–420 ms transition to the arena.
  // Support resolves on the party cards. Offensive flourishes never select a
  // target themselves, as the engine can still redirect a hit.
  document.addEventListener('battle:union:end',({detail:d})=>{
    if(!enabled()||!motion()||!voices[d.actorId])return;
    const [color,mark]=voices[d.actorId];
    const friendly=['bloom','crown','shield'].includes(mark);
    releaseWave(mark,color,friendly);
    const point=locate(friendly?party:battle.querySelector('#battle-enemy'));
    if(!point)return;
    const width=Math.min(battle.clientWidth*.75,point.w),depth=Math.min(130,point.h*.47);
    effect(point,battleDelayMs(friendly?775:630),t=>{
      const a=Math.sin(t*pi);
      ctx.globalCompositeOperation='lighter';
      if(friendly){
        ctx.save();ctx.scale(1,.28);
        ring(0,0,width*.56*out(t),color,6,a*.64);
        ring(0,0,width*.51*out(t),color,1.4,a);
        ctx.restore();
        for(let i=-5;i<=5;i++){
          const u=sat(t*1.7-Math.abs(i)*.12);
          lance(i*width*.095,depth*(1-u),pi/2,depth*3,11,color,.6*Math.sin(pi*u));
        }
      }else if(mark==='fire'||mark==='shot'){
        for(let j=0;j<9;j++){
          const u=sat(t*2-j*.115);
          const x=width*((j*5%9)/9-.46)+(1-u)*(mark==='fire'?99:230);
          const y=mark==='fire'?-point.y*(1-u):depth*(j/4-1);
          lance(x,y,mark==='fire'?-1.17:-.08,146,mark==='fire'?8:2,color,Math.sin(pi*u));
          glow(x,y,mark==='fire'?32:13,color,.82*Math.sin(pi*u));
        }
      }else{
        for(let j=0;j<9;j++){
          const ang=mark==='draw'?-.13:mark==='fist'?(j%2?-.75:.75):tau*j/9+t*.38;
          const dist=(1-t)*width*.55;
          lance(Math.cos(ang)*dist,Math.sin(ang)*dist+(mark==='draw'?j*5:0),ang,depth*1.6,2,color,.81*a);
        }
        ring(0,0,depth*(1-t),color,2,a);
      }
    });
  });
  document.addEventListener('battle:action:end',({detail:a})=>{
    if(!enabled()||!motion()||a?.kind!=='union'||!voices[a.actorId])return;
    if(!['healer','knight','princess'].includes(a.actorId)||battleState.unionGauges?.[a.actorId]!==0)return;
    const source=battleState.enemy;
    requestAnimationFrame(()=>{
      if(!enabled()||source!==battleState.enemy||!motion())return;
      for(const c of getParty())if(c.hp>0){
        const card=findMember(c.id);if(card)ward(card,voices[a.actorId][0],a.actorId,true);
      }
    });
  });
  const commands=battle.querySelector('#battle-commands');
  const info=battle.querySelector('.command-info-window');
  let hint,spend,preview;
  function unmark(){
    hint?.remove();spend?.remove();preview=null;
  }
  function forecast(b){
    if(!enabled()||!info||!b?.dataset.skill||b.disabled||b.getAttribute('aria-disabled')==='true'||battleState.busy){unmark();return}
    if(preview===b&&spend?.isConnected)return;
    unmark();
    const c=currentActor();
    if(!c||!voices[c.id])return;
    const skill=getCharacterSkills(c).find(s=>s.id===b.dataset.skill);
    const gauge=findMember(c.id)?.querySelector('.sp-track');
    if(!skill||!gauge||!Number.isFinite(skill.cost)||!c.maxSp)return;
    const cost=battleArtCost(c,skill), after=Math.max(0,c.sp-cost);
    if(c.sp<skill.cost)return;
    preview=b;
    const hue=styleOf({actorId:c.id,kind:'sp',skillId:skill.id,element:skill.element}).color;
    hint=make('div','art-cost',info);
    hint.innerHTML=emblem(c.id);
    hint.removeAttribute('aria-hidden');
    hint.style.color=hue;
    hint.append(document.createTextNode('SP '+c.sp+' → '+after));
    spend=make('i','art-spend',gauge);
    spend.style.left=100*after/c.maxSp+'%';
    spend.style.width=100*cost/c.maxSp+'%';
    if(motion()){
      animate(spend,[{scale:'0 1'},{scale:'1 1'}],235,0,'ease-out');
      animate(hint,[{opacity:.44,translate:'-7px 0'},{opacity:1,translate:'0 0'}],210);
    }
  }
  // Match the command that Enter would actually confirm when the pointer
  // remains over a different row from the keyboard cursor.
  function refreshForecast(){
    const option=commands.querySelector('.mouse-focus:enabled')||
      commands.querySelector('button:focus:enabled')||
      commands.querySelector('.keyboard-focus:enabled');
    forecast(option);
  }
  commands.addEventListener('focusin',()=>queueMicrotask(refreshForecast));
  commands.addEventListener('focusout',()=>queueMicrotask(refreshForecast));
  new MutationObserver(changes=>{
    if(!enabled()||battleState.busy){unmark();return}
    if(changes.some(c=>c.target===commands||c.target.matches('button')))refreshForecast();
  }).observe(commands,{subtree:true,childList:true,attributes:true,attributeFilter:['class']});
  battleRegalia=installRegalia({battle,enabled,motion,make,transient,locate,effect,recoil,
    paintContext:()=>ctx,ring,lance,stroke,glow,pi,tau,sat,out});
  battleDirection=installEnemyDirection({battle,enabled,motion,findMember,transient,make,place,
    locate,effect,recoil,animate,paintContext:()=>ctx,ring,lance,stroke,glow,pi,tau,sat,out});
  return {clear,identify,prepare,contact};
}

// A defender is valid only for the current action and current occurrence of
// a group. Re-resolve its node if the game replaced the cards in the meantime.
let artDefender;
document.addEventListener('battle:damage:applied',({detail:d})=>{
  if(d.side==='enemy'&&d.amount>0&&!d.statusDamage&&d.action?.side==='party'){
    artDefender={action:d.action,id:String(d.targetId)};
  }
});
document.addEventListener('battle:action:end',()=>{artDefender=null});
function confirmedDefender(){
  if(!artDefender||artDefender.action!==battleState._evAction||!matchMedia('(min-width:900px)').matches)return null;
  return [...document.querySelectorAll('#battle-enemy .enemy-group-unit')].find(u=>u.dataset.enemyId===artDefender.id);
}
