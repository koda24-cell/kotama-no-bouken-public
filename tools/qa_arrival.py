"""First route visibility, using a fresh browser profile for each run."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
out=Path("atelier-qa")
out.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True, executable_path=os.getenv("CHROMIUM_EXECUTABLE"),
        args=['--no-sandbox','--disable-dev-shm-usage','--mute-audio','--enable-unsafe-swiftshader'])
    for skip in (True,False):
        p=browser.new_page(viewport=dict(width=1440,height=900),locale="ja-JP")
        p.set_default_timeout(18000)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto("http://127.0.0.1:8765/",wait_until="domcontentloaded")
        dialog=p.locator("#opening-movie-dialog[open]")
        skip_button=p.locator("#opening-movie-close")
        movie=p.locator("#opening-movie")
        assert not p.locator("#opening-movie-dialog").evaluate("d=>d.closest('.screen')!==null")
        supported=movie.evaluate('v=>!!v.canPlayType(\'video/mp4; codecs="avc1.42E01E"\')')
        if supported:
            skip_button.click()
            dialog.wait_for(state="hidden")
        p.locator('#opening-start').click()
        p.locator('#opening-new').click()
        p.locator('#save-confirm-dialog[open] button:has-text("新規作成")').click()
        if supported:
            skip_button.wait_for()
            p.wait_for_function("""()=>{const v=document.getElementById("opening-movie");
            return v.currentSrc.includes("town-arrival.mp4")&&v.currentTime>.55&&!v.paused}""")
            assert dialog.bounding_box()['width']==1440 and skip_button.bounding_box()['width']>42
            if skip:
                p.screenshot(path=out/'arrival-playback.jpg',quality=92)
                skip_button.click()
            dialog.wait_for(state="hidden")
        p.locator("#story-event").wait_for()
        assert p.locator('body').get_attribute("data-town-intro")=="arrival" and not errors,errors
        print("Arrival story ready",dict(decoder=supported,skip=skip),flush=True)
        p.mouse.move(10,10)
        assert p.locator("#home .home-title-block").is_hidden()
        if not skip:
            story=p.locator("#story-event[data-town-intro-dialogue]")
            for index in range(4):
                p.wait_for_timeout(130)
                if story.locator(".dialogue-char-rest").count():
                    p.keyboard.press("Space")
                story.locator(".dialogue-char-rest").wait_for(state="detached")
                p.wait_for_timeout(350)
                name=story.locator("#story-event-name").text_content()
                if index:
                    assert ("コタマ" if index<3 else "セリナ") in name, name
                    assert story.locator("#story-event-speaker").is_visible()
                if index!=2:
                    p.screenshot(path=out/f"arrival-story-{index}.jpg",quality=93)
                p.keyboard.press("Enter")
            p.locator("#formation.active").wait_for()
            assert not errors, errors
        p.close()
    browser.close()
