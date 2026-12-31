/* The city facilities reuse the existing service buttons, inventory and
   weapon actions. Only the two views of the workbench have local UI state. */
(() => {
  "use strict";
  const desktop = matchMedia("(min-width: 1000px) and (min-height: 601px)");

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
  function placeSigns() {
    const rails = document.querySelectorAll("#town-service-menu,#guild-service-menu,#command-service-menu,#inn-service-menu,#shop-service-menu,#workshop-service-menu,#association .town-room-actions");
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

  function showWeapon(button) {
    const id = button.dataset.enhance || button.dataset.craft;
    if (!id || typeof itemById !== "function") return;
    const item = itemById(id);
    if (!item) return;
    const kind = typeof itemP0Kind === "function" && itemP0Kind(item);
    const icon = String(item.icon || "").toLowerCase();
    const src = kind && /^[a-z0-9_-]+$/i.test(kind)
      ? "./assets/ui/item-icons-p0/" + kind + ".png"
      : ["sword", "katana", "knuckle", "staff"].includes(icon)
        ? "./assets/ui/shop-processed/shop-" + icon + ".webp" : "";
    if (!src) return;
    const img = new Image();
    img.className = "salon-weapon";
    img.alt = "";
    img.addEventListener("error", () => img.remove(), {once: true});
    img.src = src;
    button.parentElement.prepend(img);
  }

  function prepareWorkshop() {
    const panel = document.querySelector("#training #progression-panel");
    if (!panel) return;
    let mode = "enhance";
    const refresh = () => {
      const body = document.body;
      if (body.dataset.screen !== "training" || body.dataset.trainingContext !== "workshop") {
        mode = "enhance";
        return;
      }
      const content = panel.querySelector(".training-ref-content");
      const grid = content?.querySelector(".progression-grid");
      if (!desktop.matches || !grid || grid.children.length !== 2 || content.querySelector(".salon-forge-tabs")) return;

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
    new MutationObserver(refresh).observe(document.body, {attributes: true, attributeFilter: ["data-screen","data-training-context"]});
    desktop.addEventListener("change", refresh);
    refresh();
  }

  function install() {
    placeSigns();
    prepareWorkshop();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", install, {once: true});
  else install();
})();
