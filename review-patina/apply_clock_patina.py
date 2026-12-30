#!/usr/bin/env python3
"""Apply one reviewed, deterministic clock-only update to an approved game."""
import base64, hashlib, math, random, re, struct, sys, zlib
from pathlib import Path

BASE_INDEX={
 "018b17234b44a26708a7a684eaae6f2a1949a3642870d2ea85ad8f34a6c19e8c",
 "e9dd35509128f7f654b7f59340636be466d5105b805b10e81c86d2bf14bdee8b",
}
BASE_CSS="f89514df48e0033c2e8d3a6a5b8d8353cfea55e970813d7fa6d6981a00803a21"
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def texture():
    # Original static grayscale texture: irregular coarse wear, gritty midscale
    # chips and fine grain. No external texture, no GPU turbulence per frame.
    n=480
    rng=random.Random(20261230)
    def field(k): return [[rng.random() for _ in range(k+1)] for __ in range(k+1)]
    fields=[field(k) for k in (13,67,171)]
    def sample(grid,x,y):
        a=(len(grid)-1)*x/n; b=(len(grid)-1)*y/n
        ix=int(a); iy=int(b); dx=a-ix;dy=b-iy
        dx=dx*dx*(3-2*dx);dy=dy*dy*(3-2*dy)
        return (grid[iy][ix]*(1-dx)+grid[iy][ix+1]*dx)*(1-dy)+(grid[iy+1][ix]*(1-dx)+grid[iy+1][ix+1]*dx)*dy
    rows=[]
    for y in range(n):
        v=[]
        for x in range(n):
            coarse,medium,micro=[sample(g,x,y) for g in fields]
            s=.30*coarse+.31*medium+.22*micro+.17*rng.random()
            # Correlated grain and sparse deep pits: retain readable strokes.
            a=0 if s<.33 else 4 if s<.405 else 9 if s<.48 else 13 if s<.56 else 15
            v.append(a)
        rows.append(v)
    # Tiny flaking and asymmetric scuffs, without repeating screen patterns.
    for _ in range(185):
        x=rng.randrange(3,n-3);y=rng.randrange(3,n-3)
        length=rng.randint(2,10); angle=rng.uniform(-1.25,.7)
        strength=rng.choice([3,5,7,9])
        for i in range(length):
            px=round(x+math.cos(angle)*i);py=round(y+math.sin(angle)*i)
            if 0<=px<n and 0<=py<n: rows[py][px]=min(rows[py][px],strength)
    # Four-bit grayscale PNG, luminance mask. Compact, portable, static.
    raw=b''.join(b'\0'+bytes((row[i]<<4)|row[i+1] for i in range(0,n,2)) for row in rows)
    def chunk(kind,data): return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,4,0,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'')
    histogram=[sum(row.count(a) for row in rows) for a in (0,4,9,13,15)]
    print("Original grain",len(png),"bytes; grayscale bins",histogram,"mean coverage",round(sum(sum(row) for row in rows)/(n*n*15),3))
    return base64.b64encode(png).decode()
def change(src):
    start=src.index('<div class="home-antique-clock"');end=src.index('</svg>',start)+len('</svg>')
    old=src[start:end];new=old
    # 12 angularly aligned numerals, independent transforms and intact type proportions.
    nums=0
    def radial(m):
        nonlocal nums
        x,y,label=m.group(1),m.group(2),m.group(3)
        angle=nums*30
        nums+=1
        return f'<text x="{x}" y="{y}" text-anchor="middle" dominant-baseline="central" font-size="60" transform="rotate({angle} {x} {y})">{label}</text>'
    new=re.sub(r'<text x="([\d.]+)" y="([\d.]+)" text-anchor="middle" dominant-baseline="central" font-size="60">([IVX]+)</text>',radial,new)
    assert nums==12
    grain=texture()
    maskdefs=f'''
      <!-- Static original grain on the clock only. The existing broken rim mask remains. -->
      <image id="kotama-clock-patina-grain" x="0" y="0" width="800" height="800" preserveAspectRatio="none" href="data:image/png;base64,{grain}"/>
      <mask id="kotama-clock-patina" maskUnits="userSpaceOnUse" maskContentUnits="userSpaceOnUse" x="0" y="0" width="800" height="800" style="mask-type:luminance">
        <use href="#kotama-clock-patina-grain"/>
      </mask>
      <mask id="kotama-clock-hand-patina" maskUnits="userSpaceOnUse" maskContentUnits="userSpaceOnUse" x="0" y="0" width="800" height="800" style="mask-type:luminance">
        <rect width="800" height="800" fill="white"/>
        <use href="#kotama-clock-patina-grain" opacity=".48"/>
      </mask>
'''
    assert new.count('</defs>')==1
    new=new.replace('</defs>',maskdefs+'    </defs>',1)
    new=new.replace('<g class="clock-dial-engraving"', '<g mask="url(#kotama-clock-patina)">\n    <g class="clock-dial-engraving"',1)
    new=new.replace('    <!-- Fine openwork brass hands', '    </g>\n    <!-- Fine openwork brass hands',1)
    new=new.replace('<g data-clock-hand="hour"', '<g class="clock-moving-hands" mask="url(#kotama-clock-hand-patina)">\n    <g data-clock-hand="hour"',1)
    new=new.replace('    <circle cx="400" cy="400" r="5.2"', '    </g>\n    <circle cx="400" cy="400" r="5.2"',1)
    assert new.count('url(#kotama-clock-patina)')==1 and new.count('url(#kotama-clock-hand-patina)')==1
    out=src[:start]+new+src[end:]
    assert out.count('20261230-clock-filigree-v3')==1
    return out.replace('20261230-clock-filigree-v3','20261230-clock-patina-v4',1)
if __name__=='__main__':
    root=Path(sys.argv[1])
    p=root/'index.html';css=root/'css/38-town-atelier.css'
    assert digest(p) in BASE_INDEX, ('Unexpected index baseline',digest(p))
    assert digest(css)==BASE_CSS, ('Unexpected CSS baseline',digest(css))
    src=p.read_text(); out=change(src);p.write_text(out)
    print('index',digest(p),'css',digest(css))
