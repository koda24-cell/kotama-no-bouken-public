/* Direction for incoming attacks. The turn belongs to the whole encounter,
   but the picture and caption belong to the individual acting monster. */
function installEnemyDirection({battle,enabled,motion,findMember,transient,make,place,
  locate,effect,recoil,animate,paintContext,ring,lance,stroke,glow,pi,tau,sat,out}) {
  let member=null, move=null, plate=null, hits=0;
  const current=()=>member||battleState.enemy;
  const hostile=()=>enabled()&&battleState._evAction?.side==='enemy'&&!battleState.tutorialMode;
  const individual=()=>hostile()&&!!member;
  const active=o=>hostile()&&motion()&&!o.statusDamage&&!o.confusionDamage;
  const physical='#ff9164', frost='#86dfff', purple='#d39cff', gold='#ffdc93';
  const defense='#8cedff';
  function reset(){
    clearScore();member=move=null;hits=0;plate?.remove();plate=null;
  }
  document.addEventListener('battle:enemy:unit',({detail})=>{
    member=detail.unit;move=null;hits=0;
  });
  document.addEventListener('battle:action:start',reset);
  document.addEventListener('battle:action:end',()=>{member=move=null;hits=0});
  function ink(o){
    if(o.element==='炎')return '#ff793f';
    if(o.element==='氷')return frost;
    if(o.element==='雷')return gold;
    return o.magic||o.kind==='sp'||o.element==='闇'?purple:physical;
  }
  // The existing event log announces the exact name chosen by the AI, even
  // for forced and periodic skills. Never call the AI again to guess a move.
  document.addEventListener('battle:log:push',({detail:{message}})=>{
    if(!hostile())return;
    const unit=current();
    const skill=unit?.ai?.find(a=>message.startsWith(unit.name+'は「'+a.name+'」'));
    if(!skill)return;
    move=skill; hits=0;
    plate?.remove();
    battle.querySelector('.bt-cast:not(.incoming-title)')?.remove();
    plate=transient('bt-cast incoming-title',battleDelayMs(1580));
    plate.style.setProperty('--bt-color',skill.heal?'#88e7cf':ink(skill));
    const rune=make('i','',plate);
    rune.innerHTML='<svg viewBox="0 0 48 48" stroke="currentColor" stroke-width="1.5" fill="none"><path d="M3 24L24 4L45 24L24 44Z M1 16L12 24L1 32 M47 16L36 24L47 32"/><circle cx="24" cy="24" r="11"/><path d="M24 10L27 24L24 38L21 24Z" fill="currentColor"/></svg>';
    make('small','',plate).textContent=unit.name;
    make('strong','',plate).textContent=skill.name;
    if(motion()){
      plate.classList.add('bt-play');
      animate(rune,[{rotate:'-63deg',scale:'.28'},{rotate:'0deg',scale:'1'}],335,0,'ease-out');
    }
  });
  function sourceNode(){
    const arena=document.getElementById('battle-enemy');
    if(member){
      const host=[...arena.querySelectorAll('[data-enemy-id]')].find(el=>el.dataset.enemyId===String(member.id));
      return host?.querySelector('img')||host;
    }
    return arena.querySelector('.enemy-image,.wolf-unit img,.enemy-group-unit img')||arena.querySelector('.enemy-placeholder:not([hidden])')||arena;
  }
  function portrait(id){
    const card=findMember(id);
    // renderBattle just rebuilt the row. The formation observer normally
    // applies positions on the next frame, after we need the endpoint.
    if(card&&!card.dataset.previewRow)window.kotamaBattleRefreshFormationSlots?.();
    return card?.querySelector('.battle-portrait');
  }
  function brace(victim,kind,ms){
    const icon=portrait(victim.id);
    if(!icon)return;
    const focus=transient('incoming-lock',battleDelayMs(ms));
    const box=place(focus,icon);
    focus.style.width=box.width*1.16+'px';focus.style.color=kind;
    focus.dataset.receiver=victim.id;
    animate(focus,[{scale:'1.46',rotate:'-39deg',opacity:.15},
      {scale:'1',rotate:'0deg',opacity:1,offset:.77},{scale:'.9',rotate:'7deg',opacity:0}],ms);
  }
  function approach(victim,damage,options){
    if(!active(options))return 0;
    const source=sourceNode(), start=locate(source);
    const end=locate(portrait(victim.id));
    if(!start||!end)return 0;
    const cast=!!(options.magic||options.spAttack||options.element);
    const heavy=damage>=effectiveStats(victim).maxHp*.24||move?.power>=1.3;
    const guarded=battleState.guarding?.[victim.id]||battleState.fullGuardActive;
    const hue=move?.name==='氷爪'?'#9feaff':ink(options);
    const lob=options.ranged||move?.target==='rear'&&move?.name?.includes('投');
    const cleave=move?.all&&!cast;
    const follow=hits++>0;
    // An authored GIF has already reached its own contact frame.
    if(source.hasAttribute('data-enemy-idle')&&source.src.startsWith('blob:'))return 0;
    const powered=battleRegalia.strong(move);
    const lead=follow?184:powered?456:cast?334:heavy?316:258;
    if(powered)battleRegalia.charge(start,move,lead,follow);
    const flame=options.element==='炎';
    if(flame&&current()?.fieldEnemyId==='fire-lizard'){
      // Mouth anchor for the existing right-facing salamander artwork.
      start.x+=start.w*.29;
      start.y+=start.h*.11;
    }
    const dx=end.x-start.x,dy=end.y-start.y;
    // Leave windows for the actual HP, SP and UNION readouts. A shot
    // travelling to a rear slot passes behind the front row's text.
    const labels=[...battle.querySelectorAll('#battle-party .battle-gauge-label,#battle-party .union-mini')]
      .map(locate).filter(box=>box&&box.y-box.h/2<end.y+6);
    const panelW=battle.clientWidth,panelH=battle.clientHeight;
    const distance=Math.hypot(dx,dy)||1;
    const along=dx/distance;
    const r=Math.max(33,Math.min(85,start.h*.52));
    brace(victim,guarded?defense:hue,lead);
    if(!follow&&source.id!=='battle-enemy'&&!source.hasAttribute('data-enemy-idle')){
      const thrust=cast?5:heavy?34:22;
      const shift=(x,y)=>x.toFixed(1)+'px '+y+'px';
      recoil(source,[
        {translate:'0 0',scale:'1',filter:'brightness(1)'},
        {translate:shift(-along*16,cast?-14:-6),scale:cast?'1.075':'.95 1.04',filter:'brightness(1.28)',offset:.29},
        {translate:shift(along*thrust,cast?-10:15),scale:cast?'1.02':'1.16',filter:'brightness(1.44)',offset:.49},
        {translate:shift(along*thrust*.84,cast?-6:11),scale:'1.08',filter:'brightness(1.15)',offset:.58},
        {translate:'0 0',scale:'1',filter:'brightness(1)'}
      ],lead+220);
    }
    effect(start,battleDelayMs(lead+119),t=>{
      const ctx=paintContext();
      const a=sat(t*(lead+119)/lead),u=sat((a-(follow?.02:.32))/(follow?.98:.68));
      const alpha=Math.sin(pi*t);
      ctx.globalCompositeOperation='lighter';
      if(!follow){
        const radius=r*(.52+.65*(1-out(a)));
        for(let k=0;k<4;k++){
          const theta=k*pi/2+a*(cast?2:.65);
          ring(0,0,radius,hue,1.6,alpha,theta+.15,.96);
          lance(Math.cos(theta)*radius,Math.sin(theta)*radius,theta,radius*.58,3,hue,alpha);
        }
        glow(0,0,r*.94,hue,alpha*.76);
        lance(0,-r*.13,-.09,r*3.4,3,'#fffade',alpha*(1-u));
      }
      if(cleave){
        ctx.save();ctx.scale(1,.47);
        ring(0,0,r*(.72+1.2*out(a)),hue,6,alpha,.26,2.64);
        ring(0,0,r*(.77+1.2*out(a)),'#fff8df',2,alpha,.53,2.08);
        ctx.restore();
      }
      if(u<=0)return;
      if(labels.length){
        ctx.beginPath();
        ctx.rect(-start.x,-start.y,panelW,panelH);
        for(const b of labels)ctx.rect(b.x-start.x-b.w/2,b.y-start.y-b.h/2,b.w,b.h);
        ctx.clip('evenodd');
      }
      const path=f=>[dx*f+Math.sin(f*pi)*(cast?49:14),dy*f-Math.sin(f*pi)*(cast?74:lob?114:24)];
      const head=u**1.45,tail=sat(head-.71+t**8),[x,y]=path(head);
      const angle=Math.atan2(y-path(head-.02)[1],x-path(head-.02)[0]);
      if(powered){
        const claw=move.name==='氷爪';
        for(const k of [-1,1]){
          const shift=k*(claw?18:9)*Math.sin(pi*head);
          const tipX=x+shift*Math.sin(angle),tipY=y-shift*Math.cos(angle);
          lance(tipX,tipY,angle,claw?130:92,claw?3:5,hue,alpha);
          lance(tipX,tipY,angle,claw?106:88,1.6,'#ffffff',alpha);
        }
      }
      for(let i=0;i<20;i++){
        const v=i/20,w=tail+(head-tail)*v;
        const line=[...path(w),...path(w+(head-tail)/20)];
        stroke(line,hue,1+v*(heavy?12:7),v*.65*alpha);
        stroke(line,'#fff5cb',.5+v*2,v*alpha);
        if(flame){
          const wisp=(1-v)*23+4, flicker=i*2.4+u*8;
          const x=line[0]+Math.sin(flicker)*wisp;
          const y=line[1]+Math.cos(flicker)*wisp-15*(1-v);
          glow(x,y,13+v*17,i%3?'#ff4c16':'#ffb12d',alpha*(.3+v*.36));
          lance(x,y,angle+.33*Math.cos(flicker),13+i*1.4,2.4,'#ffc153',alpha*v);
        }else if(cast)glow(line[0]+Math.sin(i*8)*18,line[1]+Math.cos(i*5)*18,6,hue,alpha*v);
      }
      if(lob)ring(x,y,9,gold,3,alpha);
      glow(x,y,cast?37:25,hue,alpha);
      lance(x,y,angle,65,cast?7:4,'#fff4e2',alpha);
    });
    return lead;
  }
  function blocked(victim,options,label){
    if(!active(options))return;
    const source=battleState.enemy;
    if(label!=='吸収'&&!battleState.guarding[victim.id]&&!battleState.fullGuardActive)return;
    requestAnimationFrame(()=>{
      if(source!==battleState.enemy||!enabled()||!motion())return;
      const icon=portrait(victim.id);
      if(!icon)return;
      respond(icon,defense,true,false,false);
      const tag=transient('incoming-block',battleDelayMs(820));
      place(tag,icon);tag.textContent=label;
      animate(tag,[{opacity:0,scale:'.75'},{opacity:1,scale:'1',offset:.15},
        {opacity:1,offset:.66},{opacity:0,translate:'0 -12px'}],820);
    });
  }
  function respond(icon,hue,guarded,heavy,ko){
    const center=locate(icon);
    if(!center)return;
    const r=Math.max(20,center.w*.52);
    const card=icon.closest('.battle-member');
    const edge=transient('incoming-edge',battleDelayMs(650));
    const box=place(edge,card);
    edge.style.width=box.width+'px';edge.style.height=box.height+'px';edge.style.color=hue;
    edge.dataset.receiver=card.dataset.partyId;
    animate(edge,[{opacity:.9},{opacity:.7,offset:.29},{opacity:0}],650);
    recoil(icon,[
      {translate:'0 0',scale:'1',filter:'brightness(1)'},
      {translate:guarded?'0 1px':heavy?'-7px 5px':'-4px 2px',scale:guarded?'1.02':'.92',filter:'brightness(1.8)',offset:.10},
      {translate:guarded?'0 1px':heavy?'-7px 5px':'-4px 2px',scale:guarded?'1.02':'.92',filter:'brightness(1.32)',offset:.25},
      {translate:'2px -2px',scale:'1.03',filter:'brightness(1)',offset:.54},
      {translate:'0 0',scale:'1',filter:'brightness(1)'}
    ],heavy?410:305);
    effect(center,battleDelayMs(ko?850:heavy?680:535),t=>{
      const ctx=paintContext(),s=out(t*1.65),fade=1-t;
      ctx.globalCompositeOperation='lighter';
      glow(0,0,r*1.55,hue,.82*fade**4);
      if(guarded){
        for(let k=0;k<2;k++){
          const path=[],radius=r*(1+s*.19+k*.23);
          for(let j=0;j<=6;j++){
            const a=pi/3*j+pi/2;
            path.push(Math.cos(a)*radius,Math.sin(a)*radius);
          }
          stroke(path,k?hue:'#e0fffd',k?1.5:3,fade);
        }
      }else{
        for(let j=0;j<(heavy?3:1);j++){
          const ang=-.88+j*.07,f=sat(t*4-j*.25);
          lance((f-.5)*r+j*9,-(f-.5)*r+j*6,ang,
            r*(heavy?4:3)*out(f),4*fade,hue,fade**2);
        }
        ring(0,0,r*(.58+s*.89),hue,3*fade,fade);
      }
      const count=ko?25:heavy?17:10;
      for(let i=0;i<count;i++){
        const a=i*2.4,rad=r*(.85+s*(.2+(i%7)*.2));
        const x=Math.cos(a)*rad,y=Math.sin(a)*rad+(ko?82:31)*t*t;
        lance(x,y,a+t,r*.55*fade,2.4*fade,i%3?hue:'#fff2cd',fade);
      }
    });
  }
  function powerful(d){
    const max=effectiveStats(getCharacter(d.targetId)).maxHp;
    return d.ko||d.amount>=max*.24;
  }
  function guard(d,guarded){
    return !d.ko&&(guarded||battleState.fullGuardActive&&d.targetId==='knight');
  }
  function formatHit(slot,d,guarded){
    if(d.action?.side!=='enemy')return;
    slot.dataset.receiver=d.targetId;
    const block=guard(d,guarded);
    const key=d.ko?'fall':block?'guard':powerful(d)?'heavy':'normal';
    slot.dataset.force=key;
    if(!motion())return;
    const digit=slot.querySelector('.combat-number');
    // Keep the real amount from the damage event; only animate its host.
    animate(slot,[{scale:'.42',opacity:.15,translate:'0 5px'},
      {scale:key==='heavy'?'1.46':'1.2',opacity:1,translate:'0 -5px',offset:.09},
      {scale:'1',translate:'0 0',offset:.21},{opacity:1,translate:'0 0',offset:.64},
      {scale:'.98',opacity:0,translate:'0 -18px'}],970);
    if(digit)digit.style.setProperty('animation','none','important');
  }
  function receive(d,guarded,icon){
    if(!icon||d.action?.side!=='enemy'||!enabled()||!motion())return false;
    const block=guard(d,guarded);
    if(!block&&!d.statusDamage)battleRegalia.shatter(locate(icon),move);
    respond(icon,block?defense:d.ko?'#ff4266':ink(d),block,powerful(d),d.ko);
    return true;
  }
  // Keep the readout on the battle surface, away from status labels. Enemy
  // cards are rebuilt between hits, including when the first target falls.
  let sequence=null;
  function clearScore(){
    if(!sequence)return;
    sequence.box?.remove();sequence=null;
  }
  document.addEventListener('battle:damage:applied',({detail:d})=>{
    if(!enabled()||d.side!=='enemy'||d.action?.kind!=='union'||d.action.side!=='party'||
       d.statusDamage||d.amount<=0||battleState._followResolving)return;
    const host=document.getElementById('battle-enemy');
    const unit=[...host.querySelectorAll('[data-enemy-id]')].find(n=>n.dataset.enemyId===String(d.targetId));
    const visual=unit?.querySelector('img')||unit||host.querySelector('.enemy-image,.enemy-placeholder:not([hidden])');
    const pos=locate(visual);
    if(!pos)return;
    if(sequence?.action!==d.action)sequence={action:d.action,count:0,total:0};
    const s=sequence;
    s.total+=d.amount;s.count++;s.box?.remove();
    const box=s.box=transient('finisher-score',battleDelayMs(1350));
    box.dataset.target=String(d.targetId);
    const total=s.count>1;
    if(total)make('small','',box).textContent=s.count+' HIT';
    const number=make('strong','',box);
    number.textContent=String(d.amount);
    if(total)make('span','',box).textContent='計 '+s.total;
    const x=Math.max(100,Math.min(battle.clientWidth-100,pos.x));
    box.style.left=x+'px';
    box.style.top=Math.max(104,pos.y-pos.h*.54-8)+'px';
    if(motion()){
      animate(box,[{opacity:0,translate:'0 9px'},{opacity:1,translate:'0 0',offset:.06},
        {opacity:1,translate:'0 0',offset:.74},{opacity:0,translate:'0 -12px'}],1340);
      animate(number,[{scale:'.6'},{scale:'1.25',offset:.4},{scale:'1'}],236);
    }
  });
  function hasScore(){
    return enabled()&&sequence?.action===battleState._evAction&&sequence?.box?.isConnected&&!battleState._followResolving;
  }
  return {hasScore,reset,individual,approach,blocked,formatHit,receive};
}
