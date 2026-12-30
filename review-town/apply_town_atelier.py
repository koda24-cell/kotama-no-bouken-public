#!/usr/bin/env python3
from pathlib import Path
import sys,hashlib
root=Path(sys.argv[1]); css=Path(sys.argv[2]).read_bytes()
index=root/'index.html'
txt=index.read_bytes(); needle=b'<link rel="stylesheet" href="./css/27-card-portrait-crop.css?v=20261221-face-crop">'
assert txt.count(needle)==1, 'stylesheet anchor missing or repeated'
assert b'38-town-atelier.css' not in txt, 'already installed'
link=b'<link rel="stylesheet" href="./css/38-town-atelier.css?v=20261230-town-wave-v1">'
index.write_bytes(txt.replace(needle,needle+b'\n  '+link,1))
path=root/'css/38-town-atelier.css'
assert not path.exists()
path.write_bytes(css)
print('new stylesheet bytes',len(css),'sha256',hashlib.sha256(css).hexdigest())
print('index sha256',hashlib.sha256(index.read_bytes()).hexdigest())
