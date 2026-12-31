/* A direct way back from the home event index. renderEventGallery replaces
   the contents each time, so use its existing toggle and re-attach the bar
   after a render. Read state and playback remain owned by the game. */
(() => {
  function install() {
    const gallery = document.getElementById('event-gallery');
    const toggle = document.getElementById('event-gallery-button');
    const menu = document.getElementById('list-button');
    if (!gallery || !toggle) return;
    const close = () => {
      if (gallery.hidden || document.body.dataset.screen !== 'home') return;
      toggle.click();
      menu?.focus({preventScroll:true});
    };
    function sync() {
      if (gallery.hidden || document.body.dataset.screen !== 'home' || gallery.querySelector('.folio-records-heading')) return;
      const bar = document.createElement('header');
      bar.className = 'folio-records-heading';
      const heading = document.createElement('h2');
      heading.textContent = '冒険の記録';
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = '閉じる';
      button.addEventListener('click', close);
      bar.append(heading, button);
      gallery.prepend(bar);
      if (document.getElementById('list-menu')?.hidden) menu?.setAttribute('aria-expanded','false');
    }
    gallery.addEventListener('keydown', e => {
      if (e.key === 'Escape' && !e.defaultPrevented && !document.querySelector('dialog[open], #story-event:not([hidden])')) close();
    });
    new MutationObserver(sync).observe(gallery, {childList:true, attributeFilter:['hidden']});
    sync();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',install,{once:true});
  else install();
})();
