/* 戦闘演出 — 表示層のみ。戦闘の乱数、待機、コマンド、セーブには触れない。 */
;(() => {
  const battle = document.getElementById('battle');
  const party = document.getElementById('battle-party');
  const commands = document.getElementById('battle-commands');
  if (!battle || !party || !commands || battle.dataset.btInstalled) return;
  battle.dataset.btInstalled = '1';
  const desktop = matchMedia('(min-width:900px)');
  const enabled = () => desktop.matches && battle.matches('.active.battle-ui-preview');
  const motion = () => !reducedCityMotion() && !document.hidden;
  const elements = new Set();
  const gauges = new Map();
  let locks=new Map();
  let actor = '', caption = null;
  const findMember = id => [...party.querySelectorAll('.battle-member')].find(n => n.dataset.partyId === String(id));
  const make = (tag, cls, parent) => {
    const el = document.createElement(tag);
    el.className = cls;
    el.setAttribute('aria-hidden', 'true');
    parent.append(el);
    return el;
  };
  function transient(cls, ms, host = battle) {
    const el = make('div', cls, host);
    elements.add(el);
    el.style.setProperty('--bt-duration', ms + 'ms');
    setTimeout(() => { el.remove(); elements.delete(el); }, ms + 50);
    return el;
  }
  const arts=installBattleArts({battle,party,enabled,motion,make,place,transient,findMember});
  function reset() {
    arts.clear();
    elements.forEach(el => el.remove());
    elements.clear();
    for(const mark of locks.values())mark.remove();
    locks.clear();
    gauges.clear();
    liveImpacts.clear();
    actor = '';
    caption = null;
  }
  // A transient effect belongs to the battle surface. It survives card redraws
  // and remains attached to the battle if the document scrolls.
  function place(el, target) {
    const host = el.offsetParent || battle;
    const box = host.getBoundingClientRect(), rect = target.getBoundingClientRect();
    const x = (rect.left + rect.width / 2 - box.left) * host.offsetWidth / box.width - host.clientLeft;
    const y = (rect.top + rect.height / 2 - box.top) * host.offsetHeight / box.height - host.clientTop;
    el.style.left = x + 'px';
    el.style.top = y + 'px';
    return rect;
  }
  function play(el, frames, duration, elapsed = 0) {
    if (!el?.animate || elapsed >= duration) return;
    el.animate(frames, {duration, delay: -elapsed, easing: 'cubic-bezier(.21,.68,.24,1)'});
  }
  // renderBattle replaces every card. Retain only value/timing, so a later
  // render continues from the same phase without restarting the highlight.
  function refreshGauge(card, type, now, animate) {
    const id = card.dataset.partyId;
    const track = card.querySelector('.' + type + '-track');
    const label = type === 'union' ? card.querySelector('.union-mini') :
      card.querySelector(type === 'hp' ? '.battle-gauge-label:not(.sp-gauge-label)' : '.sp-gauge-label');
    const fill = track?.firstElementChild;
    if (!fill || !label) return;
    const [value, max] = (label.textContent.match(/\d+/g) || []).map(Number);
    if (!(max > 0 && value >= 0)) return;
    const ratio = Math.min(1, value / max);
    track.setAttribute('role', 'meter');
    track.setAttribute('aria-label', (getCharacter(id)?.name || id) + ' ' + type.toUpperCase());
    track.setAttribute('aria-valuenow', Math.min(max, value));
    track.setAttribute('aria-valuemin', '0');
    track.setAttribute('aria-valuemax', max);
    if (type === 'union') track.style.setProperty('--bt-step', 100 / max + '%');
    if (type === 'hp' && ratio <= .45 && ratio > 0) card.dataset.btWarn = ratio <= .25 ? 'critical' : 'low';
    const key = id + '/' + type;
    let last = gauges.get(key);
    if (!last || last.ratio !== ratio) {
      last = { ratio, before: last?.ratio ?? ratio, start: now, ms: battleDelayMs(type === 'hp' ? 660 : 540) };
      gauges.set(key, last);
    }
    const elapsed = now - last.start;
    if (!animate || elapsed >= last.ms || ratio === last.before) return;
    if (ratio < last.before) {
      const trail = make('b', 'bt-trail', track);
      trail.style.left = ratio * 100 + '%';
      trail.style.width = (last.before - ratio) * 100 + '%';
      play(trail, [
        {transform:'scaleX(1)',opacity:1},
        {transform:'scaleX(1)',opacity:.95,offset:.65},
        {transform:'scaleX(0)',opacity:.4}
      ], last.ms, elapsed);
      const native = track.querySelector('.hp-loss-preview');
      if (native) native.style.visibility = 'hidden';
    } else {
      play(fill, [
        {transform:'scaleX(' + last.before / ratio + ')', filter:'brightness(2)'},
        {transform:'scaleX(1)',filter:'brightness(1)'}
      ], last.ms, elapsed);
    }
    play(label, [{filter:'brightness(2.1)'}, {filter:'brightness(1)'}], last.ms, elapsed);
  }
  function updateParty() {
    if (!enabled()) return;
    const now = performance.now(), animate = motion();
    battle.classList.toggle('bt-motion', animate);
    for (const card of party.querySelectorAll('.battle-member')) {
      for (const type of ['hp', 'sp', 'union']) refreshGauge(card, type, now, animate);
    }
    const active = party.querySelector('.active-turn,.acting-turn');
    const next = active?.dataset.partyId || '';
    if (next !== actor && next && animate) {
      play(active.querySelector('.battle-portrait'), [
        {scale:'.88', filter:'brightness(1.6)'},
        {scale:'1.055', offset:.54},
        {scale:'1', filter:'brightness(1)'}
      ], battleDelayMs(430));
    }
    actor = next;
  }
  new MutationObserver(updateParty).observe(party, {childList:true});
  new MutationObserver(() => {
    if (!battle.classList.contains('active')) reset();
  }).observe(battle, {attributes:true, attributeFilter:['class']});
  function refreshMotion() {
    if (enabled()) battle.classList.toggle('bt-motion', motion());
  }
  new MutationObserver(refreshMotion).observe(document.body, {
    attributes:true,attributeFilter:['data-city-motion','data-ui-effects']
  });
  document.addEventListener('visibilitychange', refreshMotion);
  desktop.addEventListener('change', () => { reset(); updateParty(); });
  document.addEventListener('battle:start', () => {reset(); updateParty();});
  document.addEventListener('battle:end', reset);
  document.addEventListener('battle:turn:end', () => caption?.remove());

  // The battle log is a section, so the browser does not provide the
  // keyboard behavior of a modal <dialog>. Leave its existing handlers intact.
  const log = document.getElementById('battle-log-dialog');
  if (log) {
    const close = document.getElementById('battle-log-close');
    const content = document.getElementById('battle-log-dialog-content');
    content.tabIndex = 0;
    new MutationObserver(() => {
      if (!enabled()) return;
      (log.hidden ? document.getElementById('battle-log-open') : close)?.focus({preventScroll:true});
    }).observe(log, {attributes:true,attributeFilter:['hidden']});
    log.addEventListener('keydown', event => {
      if (!enabled() || log.hidden) return;
      if (event.key === 'Escape') {
        event.preventDefault();
        close.click();
      } else if (event.key === 'Tab') {
        event.preventDefault();
        (document.activeElement === close ? content : close).focus({preventScroll:true});
      }
      event.stopPropagation();
    });
  }

  // The renderer owns target-highlight. Follow its final selection (mouse,
  // keyboard or group), keeping the lock anchored even as the panel resizes.
  const arena=battle.querySelector("#battle-enemy");
  function markTargets(){
    const targets=enabled()&&commands.querySelector("[data-enemy-target]") ?
      [...arena.querySelectorAll(".enemy-group-unit.target-highlight")] : [];
    const previous=locks.size===1?[...locks.keys()][0]:null;
    const next=new Map();
    for(const unit of targets){
      if(locks.has(unit)){next.set(unit,locks.get(unit));continue;}
      const mark=make("div","bt-sighting",unit);
      mark.innerHTML=`<svg viewBox="0 0 100 100" preserveAspectRatio="none" fill="none" stroke="currentColor">
        <path pathLength="1" d="M22 0H6L0 6V22M78 0H94L100 6V22M100 78V94L94 100H78M22 100H6L0 94V78"/>
        <path d="M0 46L3 50L0 54L-3 50ZM100 46L103 50L100 54L97 50Z" fill="currentColor"/>
      </svg><i></i>`;
      next.set(unit,mark);
      if(!motion())continue;
      play(mark.firstChild,[{scale:"1.17",opacity:.3},{scale:".98",offset:.72,opacity:1},{scale:"1"}],300);
      play(mark.querySelector("path"),[{strokeDasharray:"0 1"},{strokeDasharray:"1 0"}],320);
      const a=previous?.isConnected&&targets.length===1&&previous.getBoundingClientRect();
      const b=unit.getBoundingClientRect();
      const dx=a?a.left-b.left:0,dy=a?a.top-b.top:-21;
      play(mark.lastChild,[{translate:dx+"px "+dy+"px",opacity:.45},
        {translate:(dx*.38)+"px "+(dy*.38-10)+"px",opacity:1,offset:.51},
        {translate:"0 0"}],230);
    }
    for(const [unit,mark] of locks)if(!next.has(unit))mark.remove();
    locks=next;
  }
  if(arena){
    new MutationObserver(changes=>{
      if(locks.size||changes.some(c=>c.target.classList.contains("target-highlight")))markTargets();
    }).observe(arena,{subtree:true,attributes:true,attributeFilter:["class"]});
    new MutationObserver(markTargets).observe(commands,{childList:true});
    desktop.addEventListener("change",markTargets);
  }

  // Retain the actual buttons and native keyboard/focus handling.
  battle.addEventListener('click', event => {
    const button = event.target.closest('.command-option,.battle-preview-rail-button,.battle-preview-tabs button');
    if (!button || button.disabled || !enabled() || !motion()) return;
    const pulse = transient('bt-confirm', 280);
    const r = place(pulse, button);
    pulse.style.width = r.width + 'px';
    pulse.style.height = r.height + 'px';
  }, true);
  new MutationObserver(() => {
    if (!enabled() || !commands.childElementCount) return;
    if (battleState.menuMode === 'main') {
      battle.classList.toggle('bt-escape', !!commands.querySelector('[data-action=escape]'));
    }
    if (!motion()) return;
    const options = commands.querySelectorAll(':scope > button:not([hidden])');
    options.forEach((el, i) => {
      if (i < 10) play(el, [{translate:'-9px 0',opacity:.55},{translate:'0 0',opacity:1}], 165 + i*14);
    });
  }).observe(commands, {childList:true});

  const tones = {'炎':'#ffb372','氷':'#b3f5ff','雷':'#d1baff','風':'#85ffcc','水':'#7cbcff','闇':'#ddabff','光':'#fff5a4','聖':'#fff5a4'};
  const actionNames = {guard:'防御',item:'道具',escape:'逃げる',normal:'通常攻撃','formation-move':'編成位置入れ替え',union:'ユニオンスキル',magic:'魔法',sp:'SPスキル'};
  document.addEventListener('battle:action:start', ({detail:d}) => {
    if (!enabled()) return;
    caption?.remove();
    const ally = d.side === 'party';
    const member = ally && getCharacter(d.actorId);
    const owner = ally ? member?.name : battleState.enemy?.name;
    const action = battleState.actions?.find(a => a.actor === d.actorId);
    const skill = d.skillName || actionNames[action?.type] || actionNames[d.kind] || '攻撃';
    caption = transient('bt-cast', battleDelayMs(1850));
    caption.style.setProperty('--bt-color', ally ? tones[d.element] || '#f1d296' : '#ffb7a4');
    make('small', '', caption).textContent = owner || (ally ? '味方' : '敵');
    make('strong', '', caption).textContent = skill;
    arts.identify(caption,d);
    if (!motion()) return;
    caption.classList.add('bt-play');
    if (ally) {
      if(d.kind==='guard'){
        const source=battleState.enemy;
        // Wait for the formation observer to put rear-row members in their slots.
        queueMicrotask(()=>requestAnimationFrame(()=>{
          if(source===battleState.enemy)impact({...d,targetId:d.actorId},'guard');
        }));
      }
      const hero = battle.querySelector('.battle-preview-hero');
      if(!arts.prepare(d,hero))play(hero, [
        {translate:'14px 1px',opacity:.72},
        {translate:'-6px 0',opacity:1,offset:.62},
        {translate:'0 0',opacity:1}
      ], battleDelayMs(470));
    }
  });
  function targetFor(d) {
    if (d.side === 'party') return findMember(d.targetId)?.querySelector('.battle-portrait');
    const enemy = battle.querySelector('#battle-enemy');
    const unit = [...enemy.querySelectorAll('[data-enemy-id]')].find(n => n.dataset.enemyId === String(d.targetId));
    return unit?.querySelector('img') || unit || enemy.querySelector('.enemy-image,.enemy-placeholder,.wolf-unit img');
  }
  // Draw the trail on the stable battle surface. Enemy rows can be rebuilt on
  // the same tick as damage, before their first animation frame is painted.
  const svgNs='http://www.w3.org/2000/svg';
  const liveImpacts=new Map();
  function blade(target, size, color, arcane, powerful) {
    const ms=battleDelayMs(arcane?620:485);
    const fx=transient('bt-cut',ms);
    place(fx,target);
    fx.style.width=Math.max(104,Math.min(size*1.39,battle.clientHeight*.45))+'px';
    fx.style.color=color;
    const svg=document.createElementNS(svgNs,'svg');
    svg.setAttribute('viewBox','0 0 200 200');
    svg.setAttribute('fill','none');
    fx.append(svg);
    const path=(d,width,stroke='currentColor')=>{
      const p=document.createElementNS(svgNs,'path');
      for(const [key,value] of Object.entries({d,stroke,'stroke-width':width,'stroke-linecap':'round',pathLength:100}))p.setAttribute(key,value);
      svg.append(p);
      return p;
    };
    if(arcane){
      const loop='M100 32a68 68 0 1 1-.01 0';
      const line=path(loop,2.4);
      const seal=path('M100 33 158 133 42 133Z M100 167 42 67 158 67Z',1.1,'#ecffff');
      for(const shape of [line,seal]){
        shape.animate([{strokeDasharray:'0 100',opacity:.85},{strokeDasharray:'100 100',opacity:1,offset:.38},
          {strokeDasharray:'100 100',opacity:0}],{duration:ms,fill:'both'});
      }
      svg.animate([{transform:'scale(.25) rotate(-62deg)'},{transform:'scale(1) rotate(12deg)',offset:.42},
        {transform:'scale(1.17) rotate(33deg)'}],{duration:ms,fill:'both',easing:'ease-out'});
    }else{
      const stroke=(curve,wait)=>{
        for(const [width,ink,light] of [[8,'currentColor',.33],[2.3,'#fffde3',1]]){
          const edge=path(curve,width,ink);
          edge.animate([{strokeDasharray:'0 100',strokeDashoffset:0,opacity:light},
            {strokeDasharray:'94 100',strokeDashoffset:-6,opacity:light,offset:.32},
            {strokeDasharray:'0 100',strokeDashoffset:-100,opacity:0}],
            {duration:ms*.77,delay:wait,easing:'cubic-bezier(.22,.6,.33,1)',fill:'both'});
        }
      };
      stroke('M186 24Q152 98 13 143',0);
      if(powerful)stroke('M27 42Q94 124 175 151',ms*.19);
    }
    fx.animate([{opacity:1},{opacity:1,offset:.45},{opacity:0}],{duration:ms,fill:'both'});
  }
  function impact(d, type) {
    if (!enabled() || !motion()) return;
    const target = targetFor(d);
    if (!target) return;
    const ally = d.side === 'party';
    const singleTarget = !ally && !target.closest('.enemy-group-unit');
    // The weapon trace sits below the existing damage count and burst total.
    const key=d.side+'/'+d.targetId;
    const now=performance.now();
    if(now-(liveImpacts.get(key)??-1000)<battleDelayMs(58))return;
    liveImpacts.set(key,now);
    const layer = battle;
    const fx = transient('bt-fx bt-' + type, battleDelayMs(type === 'heal' ? 760 : 590), layer);
    const r = place(fx, target);
    const size = ally ? r.width * 1.46 : singleTarget ? Math.min(355, r.height * 1.2) : Math.min(210, Math.max(105, r.width * 1.1));
    fx.style.width = size + 'px';
    const magic = d.action?.kind === 'magic' || d.magic;
    const color = ({hurt:'#ff806d',heal:'#74ffcd',guard:'#85d9ff',evade:'#c4e7ff'})[type]
      || tones[d.element || d.action?.element] || (magic ? '#79f6ff' : '#ffe1a0');
    fx.style.setProperty('--bt-color', color);
    if(type==='strike' && r.width && r.height){
      if(arts.contact(d,target,size)){fx.remove();elements.delete(fx);return;}
      blade(target,size,color,magic,['union','sp'].includes(d.action?.kind));
      play(target,[{translate:'0 0'},{translate:'-7px -2px',offset:.16},{translate:'3px 0',offset:.49},{translate:'0 0'}],battleDelayMs(300));
    }
    if(type==='hurt'||type==='guard'||type==='heal'){
      const member=findMember(d.targetId);
      if(member){
        const wash=transient('bt-reply',battleDelayMs(510));
        const box=place(wash,member);
        wash.style.width=box.width+'px';wash.style.height=box.height+'px';
        wash.style.color=color;
        wash.animate([{opacity:0},{opacity:.82,offset:.13},{opacity:0}],{duration:battleDelayMs(510),fill:'both'});
        if(type==='hurt')play(target,[{translate:'0 0'},{translate:'-4px 0',offset:.16},{translate:'3px 0',offset:.47},{translate:'0 0'}],battleDelayMs(290));
      }
    }
    // A second crescent only on weapon hits. Native sprite work remains visible underneath.
    make('i','bt-orbit',fx);
    if (type === 'strike' || type === 'hurt') {
      if(ally)make('i', magic ? 'bt-sigil' : 'bt-edge',fx);
      make('i','bt-star',fx);
    }
    if (type === 'guard') make('i','bt-shield',fx);
    const count = ally ? 6 : 10;
    for (let j=0; j<count; j++) {
      const spark = make('i','bt-spark',fx);
      spark.style.setProperty('--bt-angle', (360*j/count + (j%3)*7) + 'deg');
      spark.style.setProperty('--bt-extent', (j%3 === 0 ? '55%' : j%3 === 1 ? '43%' : '35%'));
    }
  }
  document.addEventListener('battle:damage:applied', ({detail:d}) => {
    if (!enabled() || d.statusDamage || !(d.amount > 0)) return;
    if (d.side === 'enemy') return impact(d, 'strike');
    // The rows are numbered by the formation observer after renderBattle.
    // Read the portrait bounds in the next frame, once the row is final.
    const guarded = battleState.guarding?.[d.targetId];
    const number = findMember(d.targetId)?.querySelector(':scope > .combat-number.damage');
    const source = battleState.enemy;
    queueMicrotask(() => requestAnimationFrame(() => {
      if (!enabled() || source !== battleState.enemy) return;
      const portrait = targetFor(d);
      if (number && portrait) {
        const slot = transient('bt-number-slot', battleDelayMs(1300));
        place(slot, portrait);
        // Move the existing number once so redraws cannot erase it.
        slot.append(number);
        battleDirection.formatHit(slot,d,guarded);
      }
      if(!battleDirection.receive(d,guarded,portrait))impact(d, guarded ? 'guard' : 'hurt');
    }));
  });
  document.addEventListener('battle:damage:missed', ({detail:d}) => {
    if (d.missed) queueMicrotask(() => requestAnimationFrame(() => impact(d,'evade')));
  });
  document.addEventListener('battle:heal:applied', ({detail:d}) => {
    if (d.amount > 0) queueMicrotask(() => requestAnimationFrame(() => impact({...d,side:'party'},'heal')));
  });
})();

// Keep decoded stills mounted during consecutive hits. Animated enemies and
// changes in the encounter's membership follow the game's native renderer.
function renderExpeditionEnemies(group,markup) {
  if(!matchMedia('(min-width:900px)').matches || !group.children.length || markup.includes("data-enemy-idle")){
    return extRenderEnemyGroup(group,markup);
  }
  const template=document.createElement('template');
  template.innerHTML=markup;
  const next=[...template.content.children];
  const same=next.length===group.children.length&&next.every((row,i)=>{
    const old=group.children[i],image=old.querySelector('img');
    return old.dataset.enemyId===row.dataset.enemyId&&image&&!image.hasAttribute("data-enemy-idle")&&
      image.getAttribute("src")===row.querySelector("img")?.getAttribute("src");
  });
  if(!same)return extRenderEnemyGroup(group,markup);
  for(const [i,fresh] of next.entries()){
    const unit=group.children[i];
    unit.classList.remove("target-highlight");
    for(const selector of [":scope > span",":scope > .enemy-unit-hp",":scope > .enemy-unit-status",":scope > small"]){
      const value=fresh.querySelector(selector),prior=unit.querySelector(selector);
      if(value&&!prior)unit.append(value);
      else if(value&&!value.isEqualNode(prior))prior.replaceWith(value);
    }
  }
}
