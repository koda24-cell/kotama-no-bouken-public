/* Keep all placement and recruitment actions in formation-gallery.js.
   Only the roster's own scroll position is changed by the pager. */
(() => {
  function install() {
    const root = document.getElementById('formation');
    const roster = document.getElementById('character-roster');
    if (!root || !roster) return;
    const desktop = matchMedia('(min-width:900px) and (min-height:540px)');
    // One complete card at a time. Match the roster gap in ledger.css.
    const gap = 8;
    const pager = document.createElement('div');
    pager.className = 'folio-page';
    const range = document.createElement('span');
    range.setAttribute('aria-live', 'polite');
    function pageButton(step, label) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = step < 0 ? 'folio-prev' : 'folio-next';
      button.setAttribute('aria-controls', roster.id);
      button.setAttribute('aria-label', label);
      button.title = label;
      button.addEventListener('click', () => {
        if (button.getAttribute('aria-disabled') === 'true') return;
        const reduce = document.body.dataset.uiEffects === 'reduced' || matchMedia('(prefers-reduced-motion: reduce)').matches;
        roster.scrollBy({left:step*(roster.clientWidth+gap),behavior:reduce?'instant':'smooth'});
      });
      return button;
    }
    const prev = pageButton(-1, '前の仲間を表示');
    const next = pageButton(1, '次の仲間を表示');
    pager.append(prev, range, next);
    let columns = 0, count = 0;
    function updateRange() {
      if (pager.hidden || !pager.isConnected) return;
      const start = Math.max(0,Math.min(count-columns,Math.round(roster.scrollLeft*columns/(roster.clientWidth+gap))));
      const text = (start+1)+'〜'+(start+columns)+' / '+count+'人';
      if (range.textContent === text) return;
      range.textContent = text;
      prev.setAttribute('aria-disabled', String(start === 0));
      next.setAttribute('aria-disabled', String(start+columns === count));
    }
    let captions=[];
    function mount() {
      const header = root.querySelector('.fg-roster-heading');
      const on = desktop.matches && header && root.classList.contains('active') &&
        document.body.matches('.town-shell[data-screen="formation"]');
      if (!on) {
        pager.remove();
        roster.style.removeProperty('--folio-columns');
        for (const {slot,small,text,aria} of captions) {
          small.textContent = text;
          slot.setAttribute('aria-label',aria);
        }
        captions=[];
        return;
      }
      if (pager.parentNode !== header) {
        header.append(pager);
        captions=[];
        if (root.querySelector('.fg-move[aria-pressed=true]')) {
          for (const slot of root.querySelectorAll('#formation-gallery-rail .fg-slot')) {
            const small = slot.querySelector('small');
            if (!small) continue;
            const aria = slot.getAttribute('aria-label') || '';
            captions.push({slot,small,text:small.textContent,aria});
            const empty = slot.classList.contains('fg-slot-empty');
            const source = slot.getAttribute('aria-pressed') === 'true';
            const caption = source?'移動元':empty?'ここへ移動':'入れ替え';
            small.textContent = caption;
            const name = empty ? aria.split('（')[0] : aria;
            slot.setAttribute('aria-label',name+'　'+(source?'移動を取り消す':caption));
          }
        }
      }
      count = roster.querySelectorAll(':scope > .character-card:not([hidden])').length;
      const minWidth = Math.min(152,Math.max(104,window.innerWidth * .072));
      columns = Math.max(1,Math.min(count,Math.floor((roster.clientWidth+gap)/(minWidth+gap))));
      roster.style.setProperty('--folio-columns',String(columns));
      pager.hidden = count <= columns;
      updateRange();
    }
    roster.addEventListener('scroll',updateRange,{passive:true});
    new ResizeObserver(mount).observe(roster);
    new MutationObserver(mount).observe(root,{childList:true,attributeFilter:['class']});
    desktop.addEventListener('change',mount);
    mount();
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',install,{once:true});
  else install();
})();
