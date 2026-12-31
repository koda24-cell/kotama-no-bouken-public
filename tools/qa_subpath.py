"""Serve the real game under a non-root prefix, exactly like GitHub project Pages."""
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import os,json

out=Path("atelier-qa")
out.mkdir(exist_ok=True)
with TemporaryDirectory() as tmp, sync_playwright() as pw:
    root=Path(os.environ.get("PUBLIC_DIR","final-public")).resolve()
    assert (root/'index.html').exists()
    (Path(tmp)/"kotama-no-bouken-public").symlink_to(root, target_is_directory=True)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=tmp))
    Thread(target=server.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{server.server_port}/kotama-no-bouken-public/"
    b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE"),args=["--no-sandbox","--disable-dev-shm-usage"])
    p=b.new_page(viewport=dict(width=1363,height=936),locale="ja-JP")
    p.set_default_timeout(12000)
    p.goto(base+"?skipOpening=1",wait_until="domcontentloaded")
    p.wait_for_function("()=>document.body.dataset.screen==='home'&&typeof showScreen==='function'")
    p.evaluate("()=>{fieldState.flags[TOWN_INTRO.complete]=true;state.firstStageStarted=true;state.party=['kotama','warrior','knight','mage','healer'];showScreen('home')}")
    report={}
    def check(label,sel,pseudo,expected):
        data=p.evaluate("""async ([s,x])=>{
           const bg=getComputedStyle(document.querySelector(s),x).backgroundImage;
           const urls=Array.from(bg.matchAll(/url\\("([^"]+)"\\)/g),m=>m[1]);
           const records=[];
           for(const u of urls){const img=new Image();img.src=u;await img.decode();records.push([u,img.naturalWidth,img.naturalHeight]);}
           return records;
        }""",[sel,pseudo])
        print(label,data,flush=True)
        assert any(url==base+"assets/ui/"+expected+"-steampunk-20261224.webp" and w>500 and h>300 for url,w,h in data)
        report[label]=data
    for phase,asset in [("arrival","arrival"),("preparation","home")]:
        p.evaluate("s=>{document.body.dataset.townIntro=s}",phase)
        p.wait_for_timeout(370)
        check(phase,"#home .home-poster-background",None,asset)
    p.evaluate("()=>{delete document.body.dataset.townIntro;showScreen('shop')}")
    p.wait_for_timeout(520)
    check("shop","#shop","::before","shop")
    p.locator('#shop [data-npc-talk=miruka]').first.click()
    p.locator('#npc-talk-dialog[open]').wait_for()
    check("conversation","#shop","::before","shop")
    p.wait_for_timeout(950)
    p.screenshot(path=out/"subpath-shop.jpg",quality=93)
    (out/"subpath-results.json").write_text(json.dumps(report,indent=2))
    b.close()
    server.shutdown()
