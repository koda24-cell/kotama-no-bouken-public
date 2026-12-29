#!/usr/bin/env python3
"""Port only the approved opening changes onto the already-approved public 6F bundle."""
from pathlib import Path
import re
import json
import hashlib
import sys
import subprocess

root = Path(sys.argv[1])
report = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
before = {r["path"]: r["sha256"] for r in report["files"]}
assert len(before) == 868 and report["included_bytes"] == 309469875
assert "assets/title/opening.mp4" in before and "assets/title/town-arrival.mp4" in before

def once(text, old, new, label):
    if text.count(old) != 1:
        raise ValueError("anchor mismatch: " + label)
    return text.replace(old, new, 1)

def regex_once(text, pattern, replacement, label):
    result, n = re.subn(pattern, lambda m: replacement(m) if callable(replacement) else replacement, text)
    if n != 1:
        raise ValueError("anchor mismatch: " + label)
    return result

html = (root / "index.html").read_text(encoding="utf-8")
html = once(html, "script.js?v=20261225-public", "script.js?v=20261230-opening-launch1", "public cache version")
html = regex_once(html, r'(?m)^#opening-movie-play[^\n]*\n', "", "replay style")
html = regex_once(html, r'<button id="opening-movie-play"[^>]*>オープニング再生</button>', "", "replay button")
css = '''
#opening-movie-dialog.opening-launch[open]{position:fixed;inset:0;margin:0;width:100vw;height:100dvh;max-width:none;max-height:none;padding:0;border:0;overflow:hidden;background:#000;opacity:1;transition:opacity .32s ease}
#opening-movie-dialog.opening-launch::backdrop{background:#000;opacity:1;transition:opacity .32s ease}
#opening-movie-dialog.opening-launch #opening-movie{width:100%;height:100%;max-height:none;object-fit:contain}
#opening-movie-dialog.opening-launch #opening-movie-close{position:absolute;right:max(14px,env(safe-area-inset-right));bottom:max(14px,env(safe-area-inset-bottom));margin:0;background:#102331b8;color:#e5ebdf;border:1px solid #b7aa80}
#opening-movie-dialog.opening-launch.opening-fade-out,#opening-movie-dialog.opening-launch.opening-fade-out::backdrop{opacity:0;pointer-events:none}
@media(prefers-reduced-motion:reduce){#opening-movie-dialog.opening-launch,#opening-movie-dialog.opening-launch::backdrop{transition:none}}'''
html = regex_once(html, r'(?m)^#opening-movie-close\{[^\n]+\}$', lambda m: m.group(0) + css, "fullscreen movie styles")
assert "id=\"opening-credits-open\"" in html
assert "opening-movie-play" not in html

script = (root / "script.js").read_text(encoding="utf-8")
helper = '''function playMovieDialog(done,src,ariaLabel,{startup=false}={}){
  const dialog=$("opening-movie-dialog"),movie=$("opening-movie"),close=$("opening-movie-close");
  if(!dialog||!movie||!close||dialog.open){done();return;}
  const label=close.textContent,aria=dialog.getAttribute("aria-label"),openingSrc=movie.getAttribute("src");
  let finished=false,startTimer=0,fadeTimer=0,closing=false;
  const finish=()=>{
    if(finished)return;finished=true;clearTimeout(startTimer);clearTimeout(fadeTimer);
    movie.onplaying=null;movie.onended=null;movie.onerror=null;movie.onwaiting=null;movie.pause();
    dialog.classList.remove("opening-launch","opening-fade-out");
    close.textContent=label;dialog.setAttribute("aria-label",aria);movie.setAttribute("src",openingSrc);movie.load();
    if($("bgm-toggle")?.checked)startBgm();done();
  };
  const dismiss=()=>{
    if(closing||!dialog.open)return;closing=true;clearTimeout(startTimer);
    if(startup&&!matchMedia("(prefers-reduced-motion: reduce)").matches){dialog.classList.add("opening-fade-out");fadeTimer=setTimeout(()=>{if(dialog.open)dialog.close();},320);}
    else dialog.close();
  };
  const watchdog=()=>{clearTimeout(startTimer);startTimer=setTimeout(dismiss,startup?15000:5000);};
  dialog.classList.toggle("opening-launch",startup);
  movie.setAttribute("src",src);movie.load();
  close.textContent="スキップ";dialog.setAttribute("aria-label",ariaLabel);
  close.onclick=dismiss;movie.onended=dismiss;movie.onerror=dismiss;dialog.onclose=finish;
  stopBgm();movie.muted=!isBgmEnabled();movie.volume=bgmVolume;movie.currentTime=0;
  dialog.showModal();
  movie.onplaying=()=>clearTimeout(startTimer);movie.onwaiting=watchdog;watchdog();
  // Browsers may block audible autoplay. Retry muted once without pausing for a user gesture.
  movie.play().catch(()=>{if(!dialog.open||closing)return;if(movie.muted){dismiss();return;}movie.muted=true;movie.play().catch(dismiss);});
}
function playTownArrivalOpening(done){playMovieDialog(done,"./assets/title/town-arrival.mp4","初めて街に着くシーン");}
'''
# This specific approved public build uses playIntroMovie.
start_marker = 'function playIntroMovie('
assert script.count(start_marker) == 1 and script.count('function townIntroResume(){') == 1
start = script.index(start_marker)
end = script.index('function townIntroResume(){', start)
block = script[start:end]
assert 100 < len(block) < 5000 and 'opening-movie-dialog' in block and 'town-arrival.mp4' in block, "movie block mismatch"
names = re.findall(r'^function (\w+)\(', block, re.M)
assert set(names) == {"playIntroMovie", "playOpeningMovie", "playTownArrivalOpening"}, names
script = script[:start] + helper + script[end:]
script = once(script, ', openingMoviePending=false;', ';', 'duplicate state')
script = once(script, '  if(arrival&&openingMoviePending){openingMoviePending=false;playOpeningMovie(()=>townIntroResume());return;}\n', '', 'duplicate arrival opening')
script = once(script, 'if(forceNewGame){openingMoviePending=true;townArrivalOpeningPending=true;}', 'if(forceNewGame)townArrivalOpeningPending=true;', 'duplicate trigger')
script = once(script, 'if(forceNewGame&&townIntroPhase()!=="arrival"&&townArrivalOpeningPending){openingMoviePending=false;townArrivalOpeningPending=false;playOpeningMovie(()=>playTownArrivalOpening(()=>{}));}', 'if(forceNewGame&&townIntroPhase()!=="arrival"&&townArrivalOpeningPending){townArrivalOpeningPending=false;playTownArrivalOpening(()=>{});}', 'duplicate town opening')
script = once(script, 'document.addEventListener("pointerdown",titleAudio,{once:true});document.addEventListener("keydown",titleAudio,{once:true});return;',
              'document.addEventListener("pointerdown",titleAudio,{once:true});document.addEventListener("keydown",titleAudio,{once:true});\n    playMovieDialog(()=>{},"./assets/title/opening.mp4","オープニング",{startup:true});return;', 'startup autoplay')
old_manual = ''' const movieDialog=$("opening-movie-dialog"),movie=$("opening-movie");
 $("opening-movie-play").onclick=()=>{
  if(state.screen!=="opening"||movieDialog.open)return;
  movie.muted=!isBgmEnabled();
  movie.volume=bgmVolume;
  movieDialog.showModal();
  stopBgm();
  movie.currentTime=0;
  movie.play().catch(()=>{if(movieDialog.open)movieDialog.close();});
 };
 $("opening-movie-close").onclick=()=>movieDialog.close();
 movie.onended=()=>{if(movieDialog.open)movieDialog.close();};
 movie.onerror=()=>{if(movieDialog.open)movieDialog.close();};
 movieDialog.onclose=()=>{movie.pause();if(state.screen==="opening")startBgm();};
'''
script = once(script, old_manual, '', 'manual replay bindings')
assert "opening-movie-play" not in script and "openingMoviePending" not in script
assert "playOpeningMovie" not in script and "playIntroMovie" not in script
assert script.count('startup:true') == 1 and script.count('function playTownArrivalOpening(done)') == 1
(root / "index.html").write_text(html, encoding="utf-8")
(root / "script.js").write_text(script, encoding="utf-8")
subprocess.run(["node", "--check", str(root / "script.js")], check=True)
after = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}
assert set(after) == set(before)
changed = {p for p in before if before[p] != after[p]}
assert changed == {"index.html", "script.js"}, changed
print("Verified changes:", sorted(changed))
print("Unchanged files:", len(before) - len(changed))
