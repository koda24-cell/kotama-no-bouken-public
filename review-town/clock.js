/* Decorative local-time clock. No saved state; no gameplay, audio or network use. */
(() => {
  'use strict';

  function install() {
    const ornament = document.querySelector('#home .home-antique-clock');
    if (!ornament || ornament.dataset.clockReady) return;
    const home = ornament.closest('#home');
    const hands = {};
    for (const name of ['hour','minute','second']) {
      hands[name] = ornament.querySelector('[data-clock-hand="' + name + '"]');
      if (!hands[name]) return;
    }
    ornament.dataset.clockReady = 'true';

    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let timer = null;
    function cancel() {
      if (timer !== null) clearTimeout(timer);
      timer = null;
    }
    function active() {
      return !document.hidden &&
        document.body.dataset.screen === 'home' &&
        !document.body.hasAttribute('data-town-intro') &&
        home.classList.contains('active');
    }
    function rotate(name, degrees) {
      hands[name].setAttribute('transform', 'rotate(' + degrees.toFixed(4) + ' 400 400)');
    }
    function tick() {
      cancel();
      if (!active()) return;
      const now = new Date();
      const second = now.getSeconds();
      const minute = now.getMinutes() + (motion.matches ? 0 : second / 60);
      const hour = (now.getHours() % 12) + minute / 60;
      rotate('hour', hour * 30);
      rotate('minute', minute * 6);
      if (!motion.matches) rotate('second', second * 6);
      /* Align to the handset's clock, not elapsed timer ticks. Reduced-motion
         users see a static second hand (hidden in CSS) and minute-only updates. */
      const interval = motion.matches ? 60000 : 1000;
      const next = interval - (Date.now() % interval) + 12;
      timer = setTimeout(tick, next);
    }
    const state = new MutationObserver(tick);
    state.observe(document.body, {attributes:true, attributeFilter:['data-screen','data-town-intro']});
    state.observe(home, {attributes:true, attributeFilter:['class']});
    document.addEventListener('visibilitychange', tick);
    window.addEventListener('pageshow', tick);
    window.addEventListener('pagehide', cancel);
    if (motion.addEventListener) motion.addEventListener('change', tick);
    else if (motion.addListener) motion.addListener(tick);
    tick();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',install,{once:true});
  else install();
})();
