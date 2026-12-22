#!/usr/bin/env python3
"""Build a fresh, non-deploying 1F–6F distribution from the existing runtime scanner.
Never modifies the checkout, existing output, private bundle, or Cloudflare.
Scopes asset files, not the confidentiality of the public source repository.
"""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
from build_runtime_bundle import scan, is_denied, is_lfs_pointer, MAX_FILES, MAX_FILE

EARLY_ASSET_ROOTS = (
    "assets/3d/dungeons/b1_ancient_forest/",
    "assets/3d/dungeons/b1_closed_ruins_v3/",
    "assets/3d/dungeons/b1_layer_v4_candidates/",
    "assets/3d/dungeons/b1_nature_v6_candidates/",
    "assets/3d/dungeons/b1_sacred_forest_candidates/",
    "assets/3d/dungeons/b2_water_source/",
    "assets/models/floor2/",
    "assets/floor2-water-source/",
)
COMMON_ASSET_ROOTS = ("assets/buttons/", "assets/map-icons/", "assets/title/", "assets/pwa/",
                      "assets/ui/", "assets/vfx/", "assets/serihu/kishi/", "assets/serihu/kotama/",
                      "assets/serihu/tiyushi/", "assets/se/",
                      # 2026-12-22: NPC scene/expression art, job poses, colour masks,
                      # senior art and dungeon-entrance layers used by current screens.
                      "assets/characters/serina-scene/", "assets/characters/noel-scene/",
                      "assets/characters/smith-scene/", "assets/characters/elder-scene/",
                      "assets/characters/miruka-scene-v2/", "assets/characters/npc-expressions/",
                      "assets/characters/healer-poses/", "assets/characters/highlander-poses/",
                      "assets/characters/princess-poses/", "assets/characters/monk-poses/",
                      "assets/characters/knight-poses/", "assets/characters/color-masks/",
                      "assets/characters/mage-processed/", "assets/characters/senior-processed/",
                      "assets/story-processed/entrance-layers-20261222/")
MUSIC = {
    "assets/music/exploration/floor1/instrumental-fantasy-dungeon-exploration_bgm_20261123-225115.mp3",
    "assets/music/仕分け雨/Digilune.mp3", "assets/music/仕分け雨/Sunny_day_shopping.mp3",
    "assets/music/ストーリー/古き剣.mp3", "assets/music/ストーリー/沈黙の聖堂.mp3",
    *("assets/music/戦闘/"+x+".mp3" for x in ("Soldiers","Leathers_Motorcycle","Lower_Sanctum","Sakura_Mellows")),
}
MONSTERS = {"assets/monsters/"+n for n in (
    "e16ff5a5-7daf-4a04-a823-3ab68e474647.png","青いスライムのジャンプアニメーション.gif",
    "毒胞子を放つキノコもどき.png","suraimu.png","goburinn.webp","goburinn.png",
    "dcebcee7-80cb-4260-8ded-3680ee605f6b.png","ChatGPT 画像 2026年11月26日 14_42_04-1.png",
    "ChatGPT 画像 2026年11月26日 14_42_05-2.png","ookami.png","dragon.svg",
    "氷晶をまとった鉱石ガニ.png","氷狼の咆哮アニメーション.gif",
    "enemy_monster_attack.gif","enemy_monster_idle.gif",
    # 2026-12-22 approved early-area enemies (maou/chaos-phantom stay excluded).
    "13964637-9c62-4394-a172-31b721771096.png","33710b53-8af8-4ef3-b69b-a204696db496.png",
    "62ee5c0e-50b9-41c6-90f2-618d52d120a0.png","64bb1648-e941-4a0f-b475-0e8b1a0c1181.png",
    "7a6e64a3-1704-4d0e-b46f-006befd1801d.png","a7ceca83-c5cc-4b88-a19c-259865aa9347.png",
    "crystal-golem-v2.webp","crystalia-approved-20261221.webp","foe-bear-game.webp",
    "foe-crystal-guardian-game.webp","foe-mist-stag-game.webp","goblin-jobs-approved-20261221.webp",
    "icefish-approved-20261221.webp","slime-idle-transparent.webp","slime-idle.gif",
    "variant-slime-approved-20261221.webp","verdia-approved-20261221.webp",
    "watermirrorray-approved-20261221.webp","唸る青灰狼のアニメーション.gif",
    "炎の翼竜、咆哮する姿.gif","紫煙を纏う影の亡霊アニメーション.gif",
)}
CHARACTERS = {"assets/characters/"+n for n in (
    "assassin.svg","samurai.svg","hi-ra-.png","hi-ra-.webp","kishi.png","kishi.webp",
    "kotama.png","kotama.webp","mahoutukai.png","mahoutukai.webp","sennshi.png","sennshi.webp",
    "shopkeeper.png","shopkeeper.webp","イラスト128.1.png","イラスト128.1.webp",
    "イラスト128.2.png","イラスト128.2.webp","イラスト131.png","イラスト131.webp",
    # 2026-12-22 current approved job art (imperial イラスト131.2 stays excluded).
    "assassin.webp","gunner-approved-20261221.webp","gunner-game-20261221.webp",
    "healer-approved-20261221.webp","highlander.webp","knight-approved-20261221.webp",
    "miruka-shop-360.webp","monk-approved-20261221.webp","princess.webp",
    "princess.svg","reaper-approved-20261220.webp",
)}
BACKGROUNDS = {"assets/battle-backgrounds/"+n for n in (
    "floor-01-forest.png","floor-02-water.png","floor-02-water.webp")}
ROOT_JS = {"index.html","style.css","script.js","release-scope.js","adventure-display.js","analyze-panel.js",
           "battle-ext.js","battle-formation-ext.js","battle-formation-move-preview.js","battle-ui-preview.js",
           "battle-water-map.js","field.js","formation-gallery.js","level.js","monster-compendium.js",
           "shop-shelf.js","tutorial.js","victory-result.js",
           # 2026-12-22: modules index.html now loads (facility/workshop/NPC etc.).
           "ui-choice.js","save-transfer.js","guild-documents.js","npc-portraits.js",
           "ui-button-polish.js","facility-scene.js","workshop-scene.js",
           "battle-support-vfx.js","battle-union-vfx.js","mobile-landscape.html"}
REQUIRED = {"index.html","style.css","script.js","release-scope.js","data/field-maps.js",
            "field/field-3d-view.js","field/field-3d-b2-water.js","assets/monsters/氷晶をまとった鉱石ガニ.png",
            "assets/battle-backgrounds/floor-02-water.webp","assets/title/kotama-title.svg",*MUSIC}
LATE_SE = {"assets/se/tekikoudou/"+n+".mp3" for n in ("ドラゴンが火を吐く","ドラゴンの鳴き声1","ドラゴンの鳴き声2")}
# Explicit allowlist, including current early-area voice assets only.
EARLY_AUDIO = MUSIC | {
    "assets/se/bukikyouka/決定ボタンを押す10.mp3",
    "assets/se/haiboku/おやすみ.mp3",
    "assets/se/home/決定ボタンを押す33.mp3",
    "assets/se/senntou/ダメージ.mp3",
    "assets/se/senntou/打撃音_3.mp3",
    "assets/se/senntou/斬撃音.mp3",
    "assets/se/senntou/決定ボタンを押す15.mp3",
    "assets/se/shop/決定ボタンを押す14.mp3",
    "assets/se/syouri/アイテムを入手2.mp3",
    "assets/se/tekikoudou/16bitアタック.mp3",
    "assets/se/tekikoudou/スライムの攻撃.mp3",
    "assets/se/unionskill/キラーン！.mp3",
    "assets/se/unionskill/居合抜き1.mp3",
    "assets/se/unionskill/聖魔法.mp3",
    "assets/serihu/kishi/「ここで退くわけには…」.mp3",
    "assets/serihu/kishi/「そこ！」.mp3",
    "assets/serihu/kishi/「たあ！」.mp3",
    "assets/serihu/kishi/「もっと冷静になることです」.mp3",
    "assets/serihu/kishi/「覚悟を…決めましょう」.mp3",
    "assets/serihu/kotama/「くっ、こんなはずでは……」.mp3",
    "assets/serihu/kotama/「ぐっ！」.mp3",
    "assets/serihu/kotama/「これは強敵だな…！」.mp3",
    "assets/serihu/kotama/「とう！」.mp3",
    "assets/serihu/kotama/「やった！」.mp3",
    "assets/serihu/kotama/「効かないぞ！」.mp3",
    "assets/serihu/kotama/「受けてみろ！奥義！」.mp3",
    "assets/serihu/tiyushi/「やりました！」.mp3",
    "assets/serihu/tiyushi/「強そう…大丈夫かな…。」.mp3",
    "assets/serihu/tiyushi/「彼の者に再び命を与えよ！」.mp3",
    "assets/serihu/tiyushi/「心の準備をしないと…！」.mp3",
    "assets/serihu/tiyushi/「怖いです…」.mp3",
    "assets/serihu/tiyushi/「神の裁きを！」.mp3",
    "assets/serihu/tiyushi/「負けました…」.mp3",
}
AUDIO_SUFFIXES = {".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac", ".opus", ".aiff", ".webm"}
REVIEW_PARTS = {"reviews","rejected","reference","review","source","candidates-rejected"}

TECHNICAL_BASENAMES = {".gitignore", "SHA256SUMS.txt", "RUN.txt", "build-records.json",
                       "structural-audit.json", "SHARED_BLENDER53_QA_NOT_APPROVED.json",
                       "claude_edit_config.json", "render_manifest.json"}

PUBLIC_EXCLUDED_BASENAMES = {"maou_crystal.webp", "maou_horn.webp"}

def allowed(path):
    basename = path.rsplit("/", 1)[-1]
    if basename.lower() in PUBLIC_EXCLUDED_BASENAMES:
        return False
    if (basename in TECHNICAL_BASENAMES or basename.endswith(".log")
            or basename.endswith("-sources.json") or basename.endswith("-derivative.json")
            or basename.endswith("-derivatives.json")):
        return False
    if is_denied(path) or any(part in REVIEW_PARTS for part in path.split("/")): return False
    if Path(path).suffix.lower() in AUDIO_SUFFIXES: return path in EARLY_AUDIO
    if path in LATE_SE: return False
    if path in {"assets/story-processed/entrance-guard-20261221.webp",
                "assets/story-processed/entrance-guard-portrait-20261221.webp"}: return True
    if path.startswith("assets/"):
        return (path in MUSIC or path in MONSTERS or path in CHARACTERS or path in BACKGROUNDS
                or path.startswith(EARLY_ASSET_ROOTS + COMMON_ASSET_ROOTS))
    if path in ROOT_JS or path.startswith(("css/","data/")): return True
    if path == "preview/f1-foliage-coverage.js": return True
    if path == "field/assets/b2-frozen-waterwheel-scene.js": return True
    if re.fullmatch(r"field/[^/]+\.js",path):
        name=path.split("/")[-1]
        return not (re.search(r"(?:^b[345]-|^f3-|^field-3d-b[345])",name) or "playtest-entry" in name)
    return False

def rewrite(path,text):
    if path=="index.html":
        # Omit only generated-copy includes: isolated V3, developer tools and remote provisional
        # shop gallery (the local original art and item functionality remain).
        for name in ("field/f3-city-v3-layout.js","admin-tools.js","shop-preview-art.js"):
            pat=r'^\s*<script src="\./'+re.escape(name)+r'(?:\?[^"]*)?"[^>]*></script>\s*$'
            text,n=re.subn(pat,"",text,flags=re.M)
            if n!=1 and not (name=="shop-preview-art.js" and n==0): raise ValueError("public HTML anchor mismatch: "+name)
    elif path=="script.js":
        # admin-tools also owns the tutorial overlay reparenting. Keep that harmless
        # behavior in the generated copy, without shipping the developer module.
        text,n=re.subn(r"\binitAdminTools\(\);", '{const overlay=$("tutorial-overlay");if(overlay&&overlay.parentElement!==document.body)document.body.appendChild(overlay);}',text)
        if n!=1: raise ValueError("public admin initialization anchor mismatch")
    elif path=="release-scope.js":
        pat=r'const isolated = \[[^\n]+\]\.some\(k => window\[k\] === true\);'
        text,n=re.subn(pat,"const isolated = false; // public 6F bundle",text)
        if n!=1: raise ValueError("public scope anchor mismatch")
    return text

def build(repo,out=None):
    repo=Path(repo).resolve()
    if out is not None:
        out=Path(out).resolve()
        if out.exists() or out==repo or repo in out.parents:
            raise ValueError("output must be a new path outside the source checkout")
    scanned,*_=scan(str(repo))
    selected=set(path for path in scanned if allowed(path))
    # Explicitly include the small allowed BGM set and current core assets even if
    # the private scanner misses paths built dynamically. No private overlay is called.
    selected |= REQUIRED
    missing=[p for p in sorted(selected) if not (repo/p).is_file()]
    if missing: raise ValueError("required assets missing: "+str(missing))
    rows=[]; changes={}
    for p in sorted(selected):
        f=repo/p
        if not allowed(p) or f.is_symlink() or not f.resolve().is_relative_to(repo):
            raise ValueError("invalid asset path: "+p)
        if f.stat().st_size>MAX_FILE or is_lfs_pointer(f): raise ValueError("invalid runtime file: "+p)
        if p in {"index.html","release-scope.js","script.js"}:
            changes[p]=rewrite(p,f.read_text(encoding="utf-8")).encode()
        data=changes[p] if p in changes else f.read_bytes()
        rows.append({"path":p,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
    if len(rows)>MAX_FILES: raise ValueError("file limit")
    if out is not None:
        out.mkdir(parents=True,exist_ok=False)
        for row in rows:
            p=row["path"];dst=out/p;dst.parent.mkdir(parents=True,exist_ok=True)
            if p in changes:
                with dst.open("xb") as fp: fp.write(changes[p])
            else:
                with (repo/p).open("rb") as source, dst.open("xb") as target: shutil.copyfileobj(source,target)
            if hashlib.sha256(dst.read_bytes()).hexdigest()!=row["sha256"]: raise ValueError("copy mismatch: "+p)
    excluded=sorted(set(scanned)-selected)
    return {"profile":"public-6f","files":rows,"included_count":len(rows),
            "excluded_count":len(excluded),"included_bytes":sum(r["bytes"] for r in rows),
            "excluded_bytes":sum((repo/p).stat().st_size for p in excluded),
            "note":"Asset/path separation only; existing shared JS data can still contain later references; no deploy. Full playthrough and asset review required."}

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--repo",required=True);a.add_argument("--out",required=True);a.add_argument("--report",required=True)
    args=a.parse_args()
    report=Path(args.report).resolve();repo=Path(args.repo).resolve()
    if report.exists() or repo in report.parents: raise SystemExit("report must be a new path outside checkout")
    result=build(repo,args.out)
    with report.open("x",encoding="utf-8") as f: json.dump(result,f,ensure_ascii=False,indent=1)
    print(json.dumps({k:v for k,v in result.items() if k!="files"},ensure_ascii=False))
