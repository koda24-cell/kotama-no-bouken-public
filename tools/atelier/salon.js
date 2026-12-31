/* The city facilities reuse the existing service buttons, inventory and
   weapon actions. The workbench is local to a single workshop visit. */
(() => {
  "use strict";
  const desktop = matchMedia("(min-width: 1000px) and (min-height: 601px)");
  const reduceMotion = () => document.body.dataset.uiEffects === "reduced" ||
    matchMedia("(prefers-reduced-motion: reduce)").matches;
  const arrowRails = new WeakSet();

  // Each service gets its own outline at the same optical size. CSS paints the
  // brass and the focus glint; text and keyboard targets stay with the game.
  const signs = [
    ["[data-screen=guild]", "M3 3h18M6 3v13l6 5 6-5V3M12 6l1.5 3.5L16 11l-2.5 1.5L12 16l-1.5-3.5L8 11l2.5-1.5Z"],
    ["[data-screen=association]", "M12 2l8 3v6q0 7-8 11Q4 18 4 11V5ZM8 10l4 4 4-4M12 6v8"],
    ["[data-screen=shop]", "M3 10l2-7h14l2 7q-2 4-4.5 0-2.5 4-4.5 0-2 4-4.5 0Q5 14 3 10ZM5 12v8h14v-8M10 20v-5h4v5M9 4l-1.5 6M15 4l1.5 6"],
    ["[data-screen=inn], #economy-inn-button", "M17 4a9 9 0 1 0 3 12A8 8 0 0 1 17 4Zm1 3v5m-2.5-2.5h5M9 11v3m-1.5-1.5h3"],
    ["[data-screen=training], [data-workshop-view], [data-shop-service=enhance]", "M3 8l5-5 7 7-5 5-7-7Zm3-2 6 6M13 3q5 1 7 5l-4 2M13 12l8 7-2 2-8-8M3 19h7M5 16h3"],
    ["[data-npc-talk], #story-inn-greeting", "M12 3c-6 0-10 3-10 8 0 3 2 5 5 6l-1 4 6-3c6 0 10-3 10-7S18 3 12 3ZM7 9h10M7 12.5h6"],
    ["[data-screen=home], [data-screen=town]", "M11 5V3h9v18h-9v-2M15 12H3m5-5-5 5 5 5"],
    ["[data-screen=formation]", "M10 13a5 5 0 1 0-.1 0M2 21a8 8 0 0 1 15 0M19 8v7m-3.5-3.5h7"],
    ["[data-screen=formation]+[data-screen=formation]", "M3 8h17l-5-5m5 13H3l5 5M3 8v3m17 5v-3"],
    ["[data-guild-document=registration], #story-notice-button, #command-notice-button", "M6 3h13a2 2 0 0 1 2 2v2h-4M6 17V5a2 2 0 0 1 2-2m11 0a2 2 0 0 0-2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-2h10v2a2 2 0 0 0 2 2M9 8h5m-5 4h4"],
    ["#inn-storage-button", "M3 10V8a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4v11H3ZM3 10h18M7 4v15M17 4v15M11 10v4h2v-4"],
    ["[data-shop-service=buy]", "M3 8h18l-2 12H5ZM8 10V7a4 4 0 1 1 8 0v3M12 12v5m-2.5-2.5h5"],
    ["[data-shop-service=sell]", "M11 3h10v10l-9 9-10-10ZM17 7a1 1 0 1 0 .1 0ZM7 12l5 5m-2-8 5 5"],
    ["[data-guild-document=rank]", "M12 16a7 7 0 1 1 .1 0ZM12 5l1 3 3 1-3 1-1 3-1-3-3-1 3-1ZM7 14l-1 7 6-3 6 3-1-7"],
    ["#economy-guild-panel, #command-board-button", "M2 5h20v3H2ZM5 8v11h14V8M8 19v3m8-3v3M9 11h6m-6 4h4M12 2v3"],
    ["#economy-loan-button, #story-report-button, #economy-report-button, #command-report-button, #command-economy-report-button", "M3 5h18v14H3ZM3 6l9 7 9-7M3 18l6-7m6 0 6 7"]
  ];
  function enableArrows(rail, horizontal = false) {
    if (!rail || arrowRails.has(rail)) return;
    arrowRails.add(rail);
    const keys = horizontal ? ["ArrowLeft","ArrowRight"] : ["ArrowUp","ArrowDown"];
    rail.addEventListener("keydown", event => {
      if (!desktop.matches || event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey ||
          !keys.includes(event.key) || document.body.hasAttribute("data-town-intro") ||
          document.querySelector("dialog[open], #tutorial-overlay:not([hidden])")) return;
      const commands = Array.from(rail.querySelectorAll(":scope > button:enabled:not([hidden])"))
        .filter(button => button.offsetHeight > 0 && button.getAttribute("aria-disabled") !== "true");
      const index = commands.indexOf(event.target);
      if (index < 0 || commands.length < 2) return;
      event.preventDefault();
      const step = event.key === keys[0] ? -1 : 1;
      commands[(index + step + commands.length) % commands.length].focus();
    });
  }

  function placeSigns() {
    const rails = document.querySelectorAll("#town-service-menu,#guild-service-menu,#command-service-menu,#inn-service-menu,#shop-service-menu,#workshop-service-menu,#association .town-room-actions");
    rails.forEach(rail => enableArrows(rail));
    enableArrows(document.getElementById("shop-category-tabs"), true);
    for (const [selector, path] of signs) {
      const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" stroke="black" stroke-width="1.55" stroke-linejoin="round" stroke-linecap="round" fill="none"><path d="' + path + '"/></svg>';
      const mask = 'url("data:image/svg+xml,' + encodeURIComponent(svg) + '")';
      for (const rail of rails) {
        rail.querySelectorAll(selector).forEach(button => {
          button.style.setProperty("--salon-sign", mask);
          button.classList.add("salon-sign");
        });
      }
    }
  }

  // Preview a destination in the street's existing caption without obscuring
  // the clock or the locomotive. No navigation or side effects on hover.
  function prepareStreet() {
    const nav = document.querySelector("#town-service-menu");
    const caption = document.querySelector("#town .town-street-line");
    const name = caption?.querySelector("strong"), note = caption?.querySelector("p");
    if (!nav || !name || !note) return;
    const street = [name.textContent, note.textContent];
    let current = null;
    function describe(destination) {
      switch (destination) {
        case "guild": {
          const size = typeof getParty === "function" && typeof PARTY_LIMIT === "number"
            ? "　現在の編成　" + getParty().length + " / " + PARTY_LIMIT + "人" : "";
          return ["ギルド", "仲間の募集と編成の入れ替えができます。" + size];
        }
        case "association": return ["ルミエール冒険者組合", nav.querySelector("[data-town-pending]:not([hidden])")
          ? "報告できる任務があります。掲示板と長老の話も確認しましょう。"
          : "依頼の受注や報告、等級証の確認ができます。"];
        case "shop": return ["よろず商会 星屑", "武器や道具を買うことができます。手に入れた素材の売却もこちらへ。"];
        case "inn": {
          const quote = typeof economyInnQuote === "function" && KotamaReleaseScope.limited ? economyInnQuote() : null;
          const stay = Number.isFinite(quote?.price) ? "　宿代　" + (quote.price ? quote.price + " G" : "無料") : "";
          return ["陽だまり荘", "宿泊で仲間のHPとSPが回復します。道具や素材も預けられます。" + stay];
        }
        case "training": return ["工房", "素材を使って新しい武器を製作したり、装備中の武器を強化したりできます。"];
        case "home": return ["ホームへ", "ルミエールの街路を離れ、冒険の準備に戻ります。"];
        default: return ["町の住人", "街の暮らしや、迷宮にまつわる話を聞いてみましょう。"];
      }
    }
    function preview(button) {
      if (current === button) return;
      current = button;
      [name.textContent, note.textContent] = button ? describe(button.dataset.screen) : street;
      reveal(note, "translateY(3px)", 145);
    }
    function point(event) {
      if (!desktop.matches || document.body.hasAttribute("data-town-intro") || document.body.dataset.screen !== "town") return;
      preview(event.target.closest("button:enabled"));
    }
    nav.addEventListener("pointerover", point);
    nav.addEventListener("focusin", point);
    nav.addEventListener("pointerleave", () => preview(null));
    nav.addEventListener("focusout", () => preview(null));
    nav.addEventListener("click", () => preview(null));
    desktop.addEventListener("change", () => preview(null));
    new MutationObserver(() => {
      if (document.body.dataset.screen !== "town") preview(null);
    }).observe(document.body, {attributes: true, attributeFilter: ["data-screen"]});
  }

  // Only a chosen control animates its own new contents. The underlying
  // buttons never move and there is no overlay, timeout or deferred action.
  function reveal(node, from, duration = 225) {
    if (!node?.animate || !desktop.matches || reduceMotion() || !node.offsetHeight) return;
    node.getAnimations().filter(animation => animation.id === "salon-switch")
      .forEach(animation => animation.cancel());
    node.animate([
      {opacity: .54, transform: from, transformOrigin: "left center"},
      {opacity: 1, transform: "none", transformOrigin: "left center"}
    ], {id: "salon-switch", duration, easing: "cubic-bezier(.19,.76,.3,1)"});
  }

  function preparePanelMotion() {
    const shop = document.getElementById("shop");
    const bench = document.getElementById("training");
    for (const root of [shop, bench]) {
      if (!root) continue;
      const commands = root === shop
        ? "[data-shop-service=buy],[data-shop-service=sell],[data-category],.shop-shelf-product,[data-buyer-prev],[data-buyer-next]"
        : "[data-training-character],[data-forge-mode]";
      let frame;
      root.addEventListener("click", event => {
        const button = event.target.closest(commands);
        if (!button || button.disabled || !desktop.matches || document.body.hasAttribute("data-town-intro") ||
            (root === bench && document.body.dataset.trainingContext !== "workshop")) return;
        const changed = button.getAttribute("aria-pressed") !== "true";
        cancelAnimationFrame(frame);
        // The base shop replaces its category and ledger buttons on choice.
        // Reattach keyboard focus to their successor, never to a hidden rail.
        frame = requestAnimationFrame(() => {
          if (document.body.dataset.screen !== root.id || document.querySelector("dialog[open]")) return;
          if (root === shop && !event.detail && !button.isConnected && document.activeElement === document.body) {
            const target = button.matches("[data-category]") ? "#shop-category-tabs [aria-pressed=true]"
              : button.matches("[data-buyer-prev]") ? "[data-buyer-prev]"
              : button.matches("[data-buyer-next]") ? "[data-buyer-next]"
              : ".shop-shelf-product[aria-pressed=true]";
            root.querySelector(target)?.focus();
          }
          if (!changed || reduceMotion()) return;
          const find = selector => root.querySelector(selector);
          if (root === bench) {
            const make = find("[data-salon-task=make]");
            if (button.matches("[data-training-character]")) {
              reveal(find(".training-ref-portrait"), "translateX(-7px)");
              reveal(find(".training-ref-stats"), "translateX(6px)");
              if (make) return; // Recipes are shared across party members.
            }
            reveal(find(".progression-grid"), "none", 185);
            const section = make ? "first-child" : "last-child";
            const art = find(".progression-grid > section:" + section + " .salon-weapon");
            reveal(art, make ? "translateX(9px)" : "translateX(-9px)", 270);
          } else {
            if (!button.matches(".shop-shelf-product")) reveal(find(".shop-shelf"), "none", 195);
            const detail = find(".shop-counter-detail");
            reveal(detail, "none", 170);
            reveal(detail?.querySelector(".shop-item:not([hidden]) h3, .shop-ledger-title"), "translateX(9px)");
            detail?.querySelectorAll(".shop-item:not([hidden]) .shop-preview-track")
              .forEach(track => reveal(track, "scaleX(.68)", 290));
          }
        });
      }, true);
    }
  }

  // The board on the background follows the very same count as the rail.
  function prepareBoard() {
    const command = document.getElementById("economy-guild-panel");
    const note = document.querySelector("#association-board-object > small");
    if (!command || !note) return;
    const fallback = note.textContent;
    function update() {
      const title = desktop.matches && !command.hidden ? command.textContent.trim() : fallback;
      if (note.textContent !== title) note.textContent = title;
    }
    new MutationObserver(update).observe(command, {childList: true, attributes: true, attributeFilter: ["hidden"]});
    desktop.addEventListener("change", update);
    update();
  }

  function previewEnhancement(button, item) {
    if (!button.dataset.enhance || typeof weaponEnhancementEffectText !== "function") return;
    if (typeof weaponLevels === "undefined") return;
    const level = weaponLevels[button.dataset.enhance] || 0;
    if (level >= 5) return;
    const after = button.parentElement.querySelector("small:first-of-type");
    const before = document.createElement("small");
    before.className = "salon-current";
    before.textContent = "現在：" + weaponEnhancementEffectText(item, level);
    after?.before(before);
    after?.classList.add("salon-boost");
  }

  // The game remains authoritative about availability. For a disabled
  // action, feed the existing button hint the exact shortfall, if known.
  function explainShortfall(button) {
    if (!button.disabled || button.dataset.uiReason || button.dataset.unavailableReason) return;
    const id = button.dataset.enhance;
    const level = id ? (weaponLevels[id] || 0) + 1 : 0;
    if (level > 5) return;
    const spec = id ? {
      cost: enhancementCosts[level],
      needs: {[enhancementMaterials[id] || "slime_jelly"]: level}
    } : recipes.find(recipe => recipe.id === button.dataset.craft);
    if (!spec?.needs) return;
    const missing = [];
    for (const [key, count] of Object.entries(spec.needs)) {
      const short = count - (materials[key] || 0);
      if (short > 0) missing.push((materialNames[key] || key) + " ×" + short);
    }
    if (spec.cost > state.gold) missing.push((spec.cost - state.gold) + " G");
    if (missing.length) {
      button.dataset.salonReason = "不足　" + missing.join(" ・ ");
      button.dataset.uiReason = button.dataset.salonReason;
    }
  }

  function showWeapon(button) {
    const id = button.dataset.enhance || button.dataset.craft;
    if (!id || typeof itemById !== "function") return;
    explainShortfall(button);
    const item = itemById(id);
    if (!item) return;
    previewEnhancement(button, item);
    const kind = typeof itemP0Kind === "function" && itemP0Kind(item);
    const icon = String(item.icon || "").toLowerCase();
    const src = kind && /^[a-z0-9_-]+$/i.test(kind)
      ? "./assets/ui/item-icons-p0/" + kind + ".png"
      : ["sword", "katana", "knuckle", "staff", "shield"].includes(icon)
        ? "./assets/ui/shop-processed/shop-" + icon + ".webp" : "";
    if (!src) return;
    const img = new Image();
    img.className = "salon-weapon";
    img.alt = "";
    img.addEventListener("error", () => img.remove(), {once: true});
    img.src = src;
    button.parentElement.prepend(img);
  }

  // Circular mask adjustments for full-body art, expressed in the same
  // [height %, horizontal anchor %, top %] units as the recruitment view.
  const benchCrops = {
    knight: [897, 49, -113], warrior: [711, 45, -49],
    mage: [259, 43, -27], samurai: [464, 57, -98],
    assassin: [1146, 45, -118], gunner: [982, 51, -71],
    highlander: [897, 51, -112], princess: [982, 52, -81],
    reaper: [897, 49, -125]
  };

  function prepareWorkshop() {
    const room = document.getElementById("training");
    const panel = room?.querySelector("#progression-panel");
    const gear = room?.querySelector("#workshop-service-menu [data-workshop-view=gear]");
    if (!panel || !gear) return;
    const originalLabel = gear.textContent;
    const shortcut = document.createElement("kbd");
    shortcut.setAttribute("aria-hidden", "true");
    shortcut.textContent = "Esc";
    const atWorkshop = () => document.body.dataset.screen === "training" &&
      document.body.dataset.trainingContext === "workshop" && !document.body.hasAttribute("data-town-intro");
    const inFront = () => document.querySelector("dialog[open], #tutorial-overlay:not([hidden]), #story-event:not([hidden]), #list-menu:not([hidden])");
    let mode = "enhance";
    // Keep the disclosure on the room, outside the profile and equipment
    // markup replaced by renderProgressionPanel and shared with skill views.
    const setBench = open => {
      room.toggleAttribute("data-salon-bench", open);
      gear.textContent = open ? "作業を終える" : originalLabel;
      if (open) {
        gear.append(shortcut);
        gear.setAttribute("aria-keyshortcuts", "Escape");
      } else {
        gear.removeAttribute("aria-keyshortcuts");
      }
      if (desktop.matches && atWorkshop()) {
        gear.removeAttribute("aria-pressed");
        gear.setAttribute("aria-controls", panel.id);
        gear.setAttribute("aria-expanded", String(open));
      } else {
        gear.removeAttribute("aria-expanded");
        gear.removeAttribute("aria-controls");
        gear.setAttribute("aria-pressed", "true");
      }
    };
    // The original delegated handler has already selected its gear view.
    document.addEventListener("click", event => {
      if (!gear.contains(event.target) || !desktop.matches || !atWorkshop()) return;
      const open = !room.hasAttribute("data-salon-bench");
      setBench(open);
      if (open) {
        panel.scrollTop = 0;
        reveal(panel, "translateX(8px)", 220);
        if (!event.detail) panel.querySelector("[data-training-character][aria-pressed=true]")?.focus();
      }
    });
    document.addEventListener("keydown", event => {
      if (event.key !== "Escape" || event.defaultPrevented || !desktop.matches || !atWorkshop() ||
          !room.hasAttribute("data-salon-bench") || inFront()) return;
      event.preventDefault();
      setBench(false);
      gear.focus({preventScroll:true});
    });
    let visiting = false;
    const refresh = () => {
      if (!atWorkshop()) return;
      const content = panel.querySelector(".training-ref-content");
      const grid = content?.querySelector(".progression-grid");
      if (!grid || grid.children.length !== 2) return;
      if (!desktop.matches) {
        content.querySelectorAll(".salon-forge-tabs, .salon-weapon, .salon-current").forEach(node => node.remove());
        content.querySelectorAll(".salon-boost").forEach(node => node.classList.remove("salon-boost"));
        content.querySelectorAll("[data-salon-reason]").forEach(button => {
          if (button.dataset.uiReason === button.dataset.salonReason) delete button.dataset.uiReason;
          delete button.dataset.salonReason;
        });
        const details = content.querySelector(".salon-materials");
        if (details) details.replaceWith(details.querySelector(".material-line"));
        delete content.dataset.salonTask;
        return;
      }
      if (content.querySelector(".salon-forge-tabs")) return;

      enableArrows(panel.querySelector(".training-character-tabs"), true);
      // Ease the zoom around the mask's centre to leave room for hair and chin.
      const face = panel.querySelector(".training-ref-portrait [data-appearance-character]");
      const job = face?.dataset.appearanceCharacter;
      const crop = benchCrops[job] || window.kotamaFaceCrop?.[job];
      if (face && crop) {
        const [height, anchor, top] = crop;
        face.classList.add("salon-portrait");
        face.style.setProperty("--salon-zoom", height * .75 + "%");
        face.style.setProperty("--salon-offset", top * .75 + 12.5 + "%");
        face.style.setProperty("--salon-anchor", -anchor + "%");
      }

      // renderProgressionPanel replaces the roster and recipes together.
      // Keep the selected task when the member changes or an action succeeds.
      const tabs = document.createElement("nav");
      tabs.className = "salon-forge-tabs";
      tabs.setAttribute("aria-label", "武具工房の作業");
      function select(next) {
        mode = next;
        content.dataset.salonTask = next;
        for (const button of tabs.children) {
          button.setAttribute("aria-pressed", String(button.dataset.forgeMode === next));
        }
      }
      const count = grid.firstElementChild.querySelectorAll("[data-craft]").length;
      for (const [value, label] of [["enhance","武器強化"], ["make","武器製作"]]) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = label;
        button.dataset.forgeMode = value;
        if (value === "make") {
          const total = document.createElement("span");
          total.textContent = count + "件";
          button.append(total);
        }
        button.addEventListener("click", () => select(value));
        tabs.append(button);
      }
      enableArrows(tabs, true);
      select(mode);
      grid.before(tabs);
      grid.querySelectorAll("article > :is([data-enhance],[data-craft])").forEach(showWeapon);
      const stock = content.querySelector(".material-line");
      const materials = stock?.querySelectorAll(".material-inline");
      if (materials?.length > 2) {
        const details = document.createElement("details");
        details.className = "salon-materials";
        const summary = document.createElement("summary");
        summary.textContent = "所持素材の一覧　" + materials.length + "種";
        stock.before(details);
        details.append(summary, stock);
      }
    };
    new MutationObserver(refresh).observe(panel, {childList: true});
    const sync = () => {
      const visible = atWorkshop() && desktop.matches;
      if (visible !== visiting) {
        visiting = visible;
        mode = "enhance";
        setBench(false);
      }
      refresh();
    };
    new MutationObserver(sync).observe(document.body, {attributes: true, attributeFilter: ["data-screen","data-training-context","data-town-intro"]});
    desktop.addEventListener("change", sync);
    sync();
  }

  function install() {
    placeSigns();
    preparePanelMotion();
    prepareWorkshop();
    prepareStreet();
    prepareBoard();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", install, {once: true});
  else install();
})();
