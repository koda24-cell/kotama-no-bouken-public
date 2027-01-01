"""Apply to field/field-render.js only. Keep map visibility and mark logic intact."""
def patch(source: str) -> str:
    def sub(old,new):
        nonlocal source
        assert source.count(old)==1, old
        source=source.replace(old,new)
    sub('/* Hand-drawn adventurer map: parchment and ink tones. */',
        '/* A midnight chart, pale paths and the original hand-drawn ink marks. */')
    sub('wall: "#4a3826", floor: "#ecd9ac", path: "#e2c98f", grass: "#a8b878", water: "#7fa8b8", lava: "#c96a3a"',
        'wall: "#314459", floor: "#e3d7b6", path: "#dab676", grass: "#91c99e", water: "#6396be", lava: "#c96a3a"')
    sub('g.fillStyle = "#241a10"; g.fillRect(0, 0, W, H);',
        '''// Unseen squares remain blank. The uncharted background comes from CSS.
  g.fillStyle = "rgba(158,206,221,.19)";
  if (cell >= 8) for (let y = cell; y < H; y += cell)
    for (let x = cell; x < W; x += cell) g.fillRect(x, y, 1, 1);''')
    sub('    g.fillStyle="#2e2114"; g.fillRect(sx,sy,cell,cell);\n','')
    sub('rgba(58,40,20,.28)','rgba(16,38,57,.27)')
    sub('rgba(74,56,38,.5)','rgba(26,41,60,.48)')
    sub('rgba(184,134,46,.95)','rgba(243,206,131,.97)')
    sub('g.lineWidth=Math.max(1.2,cell*.12);','g.lineWidth=Math.max(1,cell*.075);')
    sub('fieldPaintMiniSymbol(g,"player",0,0,cell);','fieldPaintMiniSymbol(g,"player",0,0,Math.max(6,cell));')
    sub('  const ink="#38281a",paper="rgba(250,240,214,.92)";','''  // Use the same high-contrast needle on the map and in both legends.
  if (id==="player") {
    g.beginPath();
    g.moveTo(0,-.52);g.lineTo(.37,.38);g.lineTo(0,.23);g.lineTo(-.37,.38);g.closePath();
    g.lineJoin="round";g.strokeStyle="#051b31";g.lineWidth=.14;g.stroke();
    g.fillStyle="#20ccbf";g.fill();
    g.beginPath();g.moveTo(0,-.52);g.lineTo(0,.23);g.lineTo(-.37,.38);g.closePath();
    g.fillStyle="#eefffa";g.fill();
    g.restore();return;
  }
  const ink="#38281a",paper="rgba(250,240,214,.92)";''')
    start=source.index('      case "player": // compass arrow')
    end=source.index('      case "stairs_up":',start)
    source=source[:start]+source[end:]
    sub('fieldDrawMap($("field-minimap"), 12, false);','fieldDrawMap($("field-minimap"), 20, false);')
    start=source.index('  const visible=(fieldState.foes||[]).filter(f=>{',source.index('function fieldDrawMinimap()'))
    end=source.index('\n}',start)
    source=source[:start]+'''  const coordinates = `座標 ${tx+1}, ${ty+1}`;
  if (status.textContent !== coordinates) status.textContent = coordinates;
  window.KotamaExpeditionHUD?.navigate(a, tx, ty, fieldState.dir);'''+source[end:]
    sub('if(purpose.textContent!=="｜"+summary.purpose){purpose.textContent="｜"+summary.purpose;',
        'if(purpose.textContent!==summary.purpose){purpose.textContent=summary.purpose;')
    # Keep initial loading alive, but avoid drawing behind a full-screen sheet.
    sub('if (window.KotamaField3D) window.KotamaField3D.frame();',
        'if (window.KotamaField3D && (!field3DInputReady() || (!fieldState.mapOpen && !$("field-inventory-dialog")?.open))) window.KotamaField3D.frame();')
    return source
