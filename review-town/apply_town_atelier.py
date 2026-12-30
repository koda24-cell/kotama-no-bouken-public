#!/usr/bin/env python3
from pathlib import Path
import sys,hashlib
root=Path(sys.argv[1]); css=Path(sys.argv[2]).read_bytes()
parts=Path(sys.argv[2]).parent
index=root/'index.html'
txt=index.read_bytes(); needle=b'<link rel="stylesheet" href="./css/27-card-portrait-crop.css?v=20261221-face-crop">'
assert txt.count(needle)==1, 'stylesheet anchor missing or repeated'
assert b'38-town-atelier.css' not in txt, 'already installed'
link=b'<link rel="stylesheet" href="./css/38-town-atelier.css?v=20261230-town-wave-v1">'
txt=txt.replace(needle,needle+b'\n  '+link,1)
bg=b'<div class="home-poster-background" aria-hidden="true"></div>'
assert txt.count(bg)==1, 'home backdrop missing or repeated'
txt=txt.replace(bg,bg+b'\n'+(parts/'clock.html').read_bytes(),1)
assert txt.count(b'</body>')==1
js=(parts/'clock.js').read_bytes()
assert b'</script' not in js.lower()
txt=txt.replace(b'</body>',b'<script id="kotama-home-local-clock">\n'+js+b'\n</script>\n</body>',1)
index.write_bytes(txt)
path=root/'css/38-town-atelier.css'
assert not path.exists()
path.write_bytes(css)
print('new stylesheet bytes',len(css),'sha256',hashlib.sha256(css).hexdigest())
print('index sha256',hashlib.sha256(index.read_bytes()).hexdigest())
