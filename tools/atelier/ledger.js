/* Desktop keyboard navigation and a direct exit for the event index.
   Reuse the game's existing button actions, including save/menu restrictions. */
(() => {
  function install() {
    const byId = id => document.getElementById(id);
    const gallery = byId('event-gallery');
    const toggle = byId('event-gallery-button');
    const menu = byId('list-button');
    const list = byId('list-menu');
    const desktop = matchMedia('(min-width:900px) and (min-height:540px)');
    if (!gallery || !toggle || !menu || !list) return;
    // Separate the desk name from the task with a hairline, including when
    // the Japanese webfont has no full-width vertical bar. The dialog's
    // original accessible name and the recruitment controls are unchanged.
    const formation = byId('formation');
    if (formation) new MutationObserver(records => {
      if (!desktop.matches || document.body.dataset.screen !== 'formation') return;
      for (const record of records) for (const el of record.addedNodes) {
        if (!el.matches?.('dialog.fg-registration-dialog')) continue;
        const title = el.querySelector('.fg-registration-header strong');
        if (!title || title.children.length) continue;
        const [desk, task] = title.textContent.split('｜');
        if (!desk || !task) continue;
        const label = document.createElement('span');
        label.className = 'folio-desk';
        label.textContent = desk;
        title.replaceChildren(label, ' ' + task);
      }
    }).observe(formation, {childList:true});
    function closeGallery() {
      if (gallery.hidden || document.body.dataset.screen !== 'home') return;
      toggle.click();
      menu.focus({preventScroll:true});
    }
    // The game rebuilds this list when events are read. Keep just one header.
    function syncGallery() {
      if (!desktop.matches || gallery.hidden || document.body.dataset.screen !== 'home' || gallery.querySelector('.folio-records-heading')) return;
      const bar = document.createElement('header');
      bar.className = 'folio-records-heading';
      const heading = document.createElement('h2');
      heading.textContent = '冒険の記録';
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = '閉じる';
      button.addEventListener('click', closeGallery);
      bar.append(heading, button);
      gallery.prepend(bar);
      if (list.hidden) menu.setAttribute('aria-expanded','false');
      if (document.activeElement === toggle || document.activeElement === document.body) button.focus({preventScroll:true});
    }
    new MutationObserver(syncGallery).observe(gallery, {childList:true, attributeFilter:['hidden']});
    desktop.addEventListener('change', () => {
      if (!desktop.matches) gallery.querySelector('.folio-records-heading')?.remove();
      else syncGallery();
    });
    syncGallery();

    // Only activate selectors that change a view, never a consequential
    // command. In the quick menu the arrow keys merely move focus.
    document.addEventListener('keydown', e => {
      if (!desktop.matches || e.defaultPrevented || e.ctrlKey || e.altKey || e.metaKey ||
          !document.body.classList.contains('town-shell') || !e.target.matches?.('button')) return;
      const screen = document.body.dataset.screen;
      const target = e.target;
      const inMenu = list.contains(target) || target === menu;
      if (e.key === 'Escape') {
        if (inMenu && !list.hidden) {
          e.preventDefault();
          menu.click();
          menu.focus({preventScroll:true});
        } else if (gallery.contains(target) && !document.querySelector('dialog[open], #story-event:not([hidden])')) {
          e.preventDefault();
          closeGallery();
        }
        return;
      }
      const across = e.key === 'ArrowRight' || e.key === 'ArrowLeft';
      const down = e.key === 'ArrowDown' || e.key === 'ArrowUp';
      if (!across && !down) return;
      const direction = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : -1;
      let parent, stride = 1;
      if (inMenu && down) {
        if (list.hidden) menu.click();
        parent = list;
      } else if (screen === 'home' && across) {
        parent = target.closest('#field-inventory-dialog>nav, #field-inventory-dialog .field-status-party');
      } else if (screen === 'settings' && down) {
        parent = target.closest('#settings .settings-rail');
      } else if (screen === 'compendium') {
        parent = target.closest('#compendium-list');
        if (parent && down) stride = getComputedStyle(parent).gridTemplateColumns.split(' ').length;
        if (!parent && down) parent = target.closest('#compendium-categories');
      }
      if (!parent) return;
      const choices = [...parent.querySelectorAll(':scope>button:enabled')].filter(b => b.getClientRects().length);
      if (!choices.length) return;
      const current = choices.indexOf(target);
      let index = current < 0 ? (direction === 1 ? 0 : choices.length - 1) : current + direction * stride;
      // Stay in the same column when the final row has fewer cards.
      if (current >= 0 && stride > 1) {
        const column = current % stride;
        if (index >= choices.length) index = column;
        if (index < 0) index = column + Math.floor((choices.length - 1 - column) / stride) * stride;
      }
      const next = choices[(index + choices.length) % choices.length];
      if (!next) return;
      e.preventDefault();
      next.focus({preventScroll:true});
      next.scrollIntoView({block:'nearest',inline:'nearest'});
      if (parent !== list) next.click();
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',install,{once:true});
  else install();
})();
