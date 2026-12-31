"""Desktop dialogue tests. Run with Playwright and a fresh local game server on 8765."""
import json
import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path("atelier-qa")
out.mkdir(exist_ok=True)
report = {"errors": [], "conversations": [], "introductions": {}, "auto": {}}
source = Path(__file__).parent / "atelier" / "choices.json"
if not source.exists(): source = Path(__file__).with_name("choices.json")
stories = json.loads(source.read_text(encoding="utf-8")) if source.exists() else {}


def norm(s):
    return re.sub(r"\s+", "", s or "")


with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, executable_path=os.getenv("CHROMIUM_EXECUTABLE"),
                                 args=["--no-sandbox", "--disable-dev-shm-usage", "--enable-unsafe-swiftshader"])
    p = browser.new_page(viewport={"width": 1440, "height": 900}, locale="ja-JP")
    p.set_default_timeout(5000)
    p.on("pageerror", lambda exc: report["errors"].append(str(exc)))
    dialog = p.locator("#npc-talk-dialog[open]")
    speech = dialog.locator(".npc-talk-line")
    history = dialog.locator(".talk-history")
    arrow = dialog.locator("[data-npc-next]")
    buttons = dialog.locator(".reply-tray button[data-answer]:visible")

    def shot(name):
        p.mouse.move(2, 2)
        p.wait_for_timeout(310)
        p.screenshot(path=out / f"dialogue-{name}.png", timeout=20000)

    def snapshot():
        return p.evaluate("""()=>({
            screen:state.screen, gold:state.gold, party:state.party,
            members:getParty().map(c=>[c.id,c.hp,c.sp]),
            flags:fieldState.flags, equipment, materials, inventory, weaponLevels,
            ledger:economyLedger, save:localStorage.getItem('fantasyRpgSave'),
            suspended:localStorage.getItem('kotamaFieldSuspend')
        })""")

    def unchanged(before):
        after = snapshot()
        delta = [key for key in before if before[key] != after[key]]
        assert not delta, ("Conversation changed gameplay or saves", delta)

    def show(screen):
        p.evaluate("s=>showScreen(s)", screen)
        p.wait_for_function("s=>state.screen===s&&document.body.dataset.screen===s", arg=screen)
        p.wait_for_timeout(820)  # Arrival auto-greetings start at 450 ms.
        auto = dialog.is_visible()
        report["auto"][screen] = auto
        if auto:
            p.keyboard.press("Escape")
            dialog.wait_for(state="hidden")
            p.wait_for_timeout(110)

    def speak(screen, actor):
        before = snapshot()
        p.locator(f'#{screen} button[data-npc-talk="{actor}"]:visible').first.click()
        dialog.wait_for()
        assert dialog.get_attribute("data-actor") == actor
        if actor == "noel":
            p.locator(".magi-owl:visible").first.wait_for()
        return before

    def text():
        return norm(speech.evaluate("el=>el.getAttribute('aria-label')||el.textContent"))

    def log():
        return norm(history.text_content())

    def finish():
        """Complete just this typewriter line with Space and check it never advances two pages."""
        original = text()
        assert original
        if speech.locator(".dialogue-char-rest").count():
            p.keyboard.press("Space")
        speech.locator(".dialogue-char-rest").wait_for(state="detached")
        assert dialog.is_visible() and text() == original, ("Skipped a page", original)
        return original

    def next_line(previous):
        p.wait_for_function(r"""previous=>{
          const el=document.querySelector('#npc-talk-dialog[open] .npc-talk-line');
          if (!el) return false;
          const value=(el.getAttribute('aria-label')||el.textContent).replace(/\s+/g,'');
          return value && value!==previous;
        }""", arg=previous)

    def answer(screen, actor, index, keyboard):
        save_shot = sum(r["actor"]==actor for r in report["conversations"])<2
        before = speak(screen, actor)
        assert arrow.evaluate("(el) => el === document.activeElement"), ("unexpected focus", actor)
        greeting = finish()
        assert buttons.count() == 0
        assert arrow.is_visible()
        if index:
            p.keyboard.press("Space")
        else:
            speech.click()
        next_line(greeting)
        question = text()
        # Answers may be absent, hidden or disabled while the question is typing.
        assert p.evaluate("""()=>{
            const d=document.querySelector('#npc-talk-dialog[open]');
            if(!d.querySelector('.npc-talk-line .dialogue-char-rest')) return false;
            return [...d.querySelectorAll('.reply-tray button[data-answer]')].every(b=>
              b.disabled || b.closest('[inert]') || !b.getClientRects().length ||
              getComputedStyle(b).visibility==='hidden' || getComputedStyle(b).pointerEvents==='none');
        }"""), ("Typing guard missing", actor)
        if not keyboard and index == 0 and actor == "miruka":
            # Also exercise a natural typewriter completion with no advance input.
            speech.locator(".dialogue-char-rest").wait_for(state="detached", timeout=10000)
        else:
            finish()
        buttons.nth(1).wait_for()
        assert buttons.count() == 2 and all(buttons.nth(n).is_enabled() for n in (0, 1))
        assert history.is_visible() and greeting in log(), (actor, greeting, log())
        assert arrow.is_hidden(), ("Unexpected ▼ during question", actor)
        prior = log()
        options = [norm(t) for t in buttons.all_inner_texts()]
        assert all(options) and options[0] != options[1]
        # A click on the dialogue body followed by Space must leave the choice pending.
        for event in (lambda: speech.click(), lambda: p.keyboard.press("Space")):
            event()
            p.wait_for_timeout(90)
            assert dialog.is_visible() and buttons.count() == 2 and text() == question and log() == prior
        if not index and save_shot:
            shot(actor + "-question")
            face=dialog.locator(".npc-talk-face")
            origin=face.bounding_box()
            dialog.locator(".scene-hide").click()
            assert dialog.locator(".scene-return").is_visible() and speech.is_hidden()
            assert history.is_hidden() and buttons.count()==0
            assert face.bounding_box()==origin
            if actor=="noel": shot(actor + "-view")
            p.mouse.click(277,319)
            assert dialog.is_visible() and speech.is_visible() and text()==question and buttons.count()==2
            unchanged(before)
            for k in ["Escape","Space","h"]:
                p.keyboard.press("h")
                assert speech.is_hidden()
                p.keyboard.press(k)
                assert dialog.is_visible() and speech.is_visible() and text()==question and buttons.count()==2
                assert log()==prior
        if keyboard:
            if index:
                p.keyboard.press("ArrowUp")
                assert buttons.nth(index).evaluate("el=>el===document.activeElement")
                if actor=="noel":
                    p.keyboard.down("Enter")
                    for _ in range(4):
                        p.keyboard.down("Enter")
                    p.keyboard.up("Enter")
                else:
                    p.keyboard.press("Space")
            else:
                p.keyboard.press("1")
        elif actor=="miruka" and not index:
            buttons.nth(index).dblclick(delay=35)
            assert p.evaluate("getSelection().type!=='Range'")
        else:
            buttons.nth(index).click()
        next_line(question)
        reply = finish()
        assert buttons.count() == 0 and arrow.is_visible()
        assert history.is_visible()
        transcript = log()
        label = re.sub(r"^(?:[12１２][.．、:：)]?|[①②])", "", options[index])
        assert label in transcript and question in transcript, (actor, label, question, transcript)
        records = stories[actor]
        matching = [item for item in records if norm(item["prompt"]) == question]
        assert len(matching)==1, (actor, question)
        if matching:
            expected_label, expected_text, *poses = matching[0]["options"][index]
            if poses:
                assert dialog.locator(".npc-talk-face").get_attribute("src").endswith(f"miruka-P{poses[0]}.webp")
            assert norm(expected_label) in label and norm(expected_text) == reply, (actor, index, reply)
        report["conversations"].append(dict(actor=actor, number=index+1, question=question,
                                             answers=options, reply=reply, history=transcript,
                                             checked_script=bool(matching)))
        if save_shot: shot(actor + "-answer-" + str(index + 1))
        if index:
            speech.click()
        else:
            p.keyboard.press("Space")
        dialog.wait_for(state="hidden")
        p.wait_for_timeout(100)
        unchanged(before)
        print(actor, index+1, label, reply, flush=True)

    try:
        p.goto("http://127.0.0.1:8765/?skipOpening=1", wait_until="domcontentloaded", timeout=60000)
        p.wait_for_function("""()=>typeof showScreen==='function'&&typeof KotamaDialogue!=='undefined'
            &&typeof fieldState!=='undefined'&&document.body.dataset.screen==='home'""", timeout=30000)
        p.evaluate("""()=>{
          state.party=['kotama','warrior','knight','mage','healer']; state.gold=120;
          state.firstStageStarted=true; economyRestore(null);
          fieldState.flags[TOWN_INTRO.complete]=true; fieldState.flags['story-6f-inn-greeting']=true;
          inventory.potion=3; materials.slime_jelly=2;
          economyLedger.workshopIntroduced=true; economyLedger.firstStayed=true;
          $('bgm-toggle').checked=$('se-toggle').checked=false;
          dialogueSpeed='normal'; showScreen('home');
        }""")
        for scene, npc in [("shop", "miruka"), ("training", "smith"), ("inn", "noel")]:
            show(scene)
            for n,choice in enumerate((0,1,0,1,1,0,1,0)):
                answer(scene, npc, choice, n>=4)
            assert len({(r["question"],r["number"]) for r in report["conversations"] if r["actor"]==npc}) == 8

        # Ordinary linear dialogue still retains past lines with the standard ▼.
        show("guild")
        assert not report["auto"]["guild"]
        before = speak("guild", "serina")
        greeting = finish()
        arrow.click()
        next_line(greeting)
        second = finish()
        assert history.is_visible() and greeting in log() and buttons.count() == 0 and arrow.is_visible()
        shot("serina-history")
        p.keyboard.press("Escape")
        dialog.wait_for(state="hidden")
        unchanged(before)
        report["linear"] = [greeting, second]

        # Inspect first-time introductions separately, stopping before any save or free stay.
        if p.evaluate("()=>KotamaReleaseScope.limited"):
            for scene, npc, flag in (("training", "smith", "workshopIntroduced"), ("inn", "noel", "firstStayed")):
                p.evaluate("([s,f])=>{economyLedger[f]=false;showScreen(s)}", [scene, flag])
                dialog.wait_for()
                assert dialog.get_attribute("data-actor") == npc
                first = finish()
                assert arrow.is_visible() and buttons.count() == 0
                arrow.click()
                next_line(first)
                second = finish()
                assert arrow.is_visible() and buttons.count() == 0
                report["introductions"][npc] = [first, second]
                p.keyboard.press("Escape")
                dialog.wait_for(state="hidden")
                assert p.evaluate("flag=>!economyLedger[flag]", flag)
        assert not report["errors"], report["errors"]
    except Exception:
        p.screenshot(path=out / "dialogue-failure.png", timeout=20000)
        raise
    finally:
        (out / "dialogue-results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        browser.close()
