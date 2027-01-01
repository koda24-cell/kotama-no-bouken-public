
// 迷宮の道中譚「帰り鈴」。地形や階段の進行条件から独立した、各階二〜三つの短い場面。
window.KotamaTrail = (() => {
  const episodes = {
    1: [
      { after: 4, title: "ひと足ぶんの鈴", hint: "道を進み、鈴の音を追う",
        ask: "……りん。足を止めたのに、鈴の音だけが、もう一歩ぶん近づいてきた。",
        options: ["かかとで二度、地面を鳴らす", "息をひそめて待つ"],
        notes: ["かかとを鳴らすと、木の奥から二度、鈴の返事があった。", "息をひそめて待つと、遅れてもう一度、鈴が鳴った。"],
        lines: ({ first, ally }) => [
          narr(first ? "とん、とん。木々の奥で、りん、りん。最後の一音だけ、少し遅れた。" : "葉擦れがやんだ。もう何も聞こえないと思った頃、か細い音が、あと一度。"),
          ally("今度はこっちの番だね。あの音、追いかけよう！", "……ふたつで、ひとつの合図かな。", "二つ目の音、ずいぶん急いで追いついてきたね。", "二度、ですね。次に聞こえたら、足を止めましょう。", "二つの音の間を覚えて、歩き出した。")
        ] },
      { after: 14, title: "最後尾の約束", hint: "道を進み、二度鳴る理由を探る",
        notes: ["帰り鈴が二度鳴ったら、最後の一人を待つ。古い札には二人分の筆跡があった。"],
        lines: ({ ally, hero }) => [
          narr("枝先に真鍮の鈴。下がっている札には『二度鳴ったら、最後の一人を待て』。その下に小さく『いつも待たせてごめん』。"),
          ally("裏にもある！　ほら、『次はこっちが遅れる番』だって。", "裏の字は別の人だ。『次はこっちが遅れる番』。", "裏にもお返事があるよ。『次はこっちが遅れる番』だって。", "裏に、別の筆跡で……『次はこっちが遅れる番』。", "札を返すと、違う筆跡で『次はこっちが遅れる番』。"),
          hero("ふふっ。遅れるの、順番にしてたんだ。……いいね、この帰り鈴。")
        ] },
      { after: 39, title: "小さな遅刻魔", hint: "足元で揺れる草の先へ",
        notes: ["かかとで合図すると、子ウサギが二跳ね。最後の一匹を待つ親のもとへ駆けていった。", "草むらの前で静かに待つと、遅れていた子ウサギが親のもとへ駆けていった。"],
        lines: ({ first, ally }) => [
          narr("草の陰から、小さな耳が二つ。" + (first ? "かかとで、とん、とん。子ウサギも真似して、とん、とん。跳ねた先には、じっと待っていた大きな耳。" : "息をひそめて道を譲ると、子ウサギが跳ね出した。駆け寄った先には、じっと待っていた大きな耳。")),
          ally("よし、追いついた！　……こっちの最後尾も、いるよね？", "……最後の一匹が追いつくまで、ずっと待ってたんだ。", "待っててくれるって、わかってたんだね。いい顔してる。", "最後の一匹まで、揃ったようですね。……では、こちらも点呼です。", "大きな耳が一度こちらを向いた。二羽は揃って、草むらの向こうに消えた。")
        ] }
    ],
    2: [
      { after: 5, title: "ちぐはぐな足跡", hint: "木の根に残る足跡をたどる",
        notes: ["根をまたぐたび、大きな靴の歩幅が小さくなる。隣には、片足を引いた跡。"],
        lines: ({ ally }) => [
          narr("太い根をまたぐたび、大きな靴の歩幅が小さくなる。しまいには、靴ひとつ分ほどになった。"),
          ally("見て、横にもうひとり！　こっちは片足を引きずってる。", "隣の跡と歩幅が合った。……肩を貸したんだ。", "ここから、二人でゆっくり歩いたんだね。片足をかばいながら。", "横にもう一人分。足を痛めた方に、歩幅を合わせたようです。", "すぐ隣に、片足を引きずった跡。ここから二人の歩幅がぴたりと揃う。")
        ] },
      { after: 20, title: "根っこの道しるべ", hint: "歩幅の揃う先で灯の印を探す",
        notes: ["木の根に灯火の絵。けがをした人を見つけたら、近くの灯火まで付き添える。"],
        lines: ({ ally, hero, flags }) => [
          narr("低い根に、煤で描いた小さな炎。かがんでみると、すぐ下に『ここからは、ひと息ずつ』。"),
          ally("そっか！　肩を借りると、目線はこの高さだ！", "……下を向いて歩く人にも、見える高さだ。", "下を向いて歩いてても、これなら見つけられるね。", "肩を借りて歩いている人にも、これなら見えますね。", "肩を借りて下を向いて歩く人の、ちょうど目の高さだ。"),
          hero(flags["story-6f-rescue-safe"] ? "あの人も、灯のそばで今ごろひと息つけてるかな。" : flags["story:rescue:accepted"] ? "もうひと息。近くの灯火を調べて、あの人を休ませてあげよう。" : "安らぎの灯火の印だね。近くで動けない人がいたら、声をかけよう。")
        ] },
      { after: 33, title: "杖の置き場所", hint: "曲がった根の先に残る印を探す",
        notes: ["『次の人へ』と刻まれた杖。かがめない人の手にも届くよう、根のくぼみに立てかけた。"],
        lines: ({ ally, flags }) => [
          narr("根のすき間に、杖が一本転がっている。何度も握られて、つやつやになった柄の裏に『次の人へ』。"),
          ally("これじゃ、しゃがめないと拾えないよ。……よし、ここならどう？", "足を痛めていたら、拾うのも大変だ。立てておこう。", "足が痛いと、かがむのもつらいよね。ここに掛けておこうか。", "この高さに立てておけば、かがまずに取れますね。", "足を痛めた人がかがまずに取れる高さを探した。"),
          narr("杖を根のくぼみに立てかけた。" + (flags["story-6f-rescue-safe"] ? "灯火で別れたあの人も、帰りにここを通るだろうか。" : "風に揺れても、もう倒れない。"))
        ] }
    ],
    3: [
      { after: 6, title: "水鏡の手紙", hint: "水面に浮かぶ白い影を追う",
        ask: "水たまりに小さな紙包みが浮いている。手を伸ばすたび、波に押されて遠ざかる。",
        options: ["大きな葉ですくう", "波が返るのを待つ"],
        notes: ["大きな葉で紙包みをすくった。薬草の匂いがする。", "返す波が紙包みを岸へ運んだ。薬草の匂いがする。"],
        lines: ({ ally, first }) => [
          narr(first ? "葉の舟に乗せると、紙包みはすんなり手のひらに収まった。ふわっと苦い、薬草の匂い。" : "縁に当たって戻った波が、紙包みをそっと足元に置いた。薬草の匂いがする。"),
          ally("あ、字がにじむ！　開くのは乾いてからだね。", "インクが流れる。……少し乾かそう。", "あわてないで。乾いたら、そっと開こうね。", "文字が消えそうです。乾くまで開かずにいましょう。", "インクがにじまないよう、そっと風に当てた。")
        ] },
      { after: 14, title: "二人分の処方", hint: "歩きながら紙包みを乾かす",
        notes: ["『ひとり分だと、あいつは必ずこっちに譲るから』。両面に、別々の字で同じ頼みごと。"],
        lines: ({ hero, ally, first, flags }) => [
          narr((first ? "葉から外した紙を" : "乾いた包み紙を") + "開く。『薬は二人分。ひとり分だと、あいつは必ずこっちに譲るから』。"),
          ally("待って！　裏にも同じこと書いてある！　字は全然ちがうのに！", "……裏も一字一句同じ。筆跡は、まるで違う。", "あら。裏にも同じお願いが、別の人の字で書いてあるよ。", "裏も同じ文です。ですが、こちらは別の方の字ですね。", "裏返すと、まったく同じ一文が、別の筆跡で書かれていた。"),
          hero(flags["a1-herb-girl"] ? "ミナの言ってた、もう一人分の薬……。受け取りに来てくれるといいな。" : "もう。そこまで似た者同士なら、せーので一緒に飲めばいいのに。")
        ] }
    ],
    4: [
      { after: 5, title: "値札のない石", hint: "霜の中のきらめきをたどる",
        notes: ["足元の鉱石は片面だけ磨かれ、二本の細い傷がついていた。"],
        lines: ({ hero, ally }) => [
          hero("わっ、きれい！　これだけ光る石なら、町でいくらに……あれ？"),
          narr("霜の中に並ぶ鉱石は、どれも片面だけが鏡のように磨かれている。端には、細い傷が二本。"),
          ally("こっちの石にも二本！　置いてある向きにも、何かありそう！", "石はこのままで。……向きに意味がありそうだ。", "拾う前に、並べた人の気持ちを考えてみようか。", "動かすのは待ちましょう。どれも同じ方を向いています。", "石を動かさず、磨かれた面の向きを確かめることにした。")
        ] },
      { after: 30, title: "帰り道の星", hint: "石を動かさず、きらめく先へ",
        notes: ["振り返ると、磨いた石が道に沿って光る。帰りの人にだけ見える星を残した。"],
        lines: ({ hero, ally }) => [
          narr("ふと振り返る。通り過ぎた石のひとつひとつに、手元の明かりが映り込んだ。細い星の列が、来た道を縁取っている。"),
          ally("行きには見えない、帰り道の星だ！", "帰る人の目にだけ、光が戻る角度か。", "帰りにだけ見える星だねえ。……きれい。", "この角度なら、帰る人の足元に明かりが届きますね。", "行きには気づかない、帰り道だけの星空だ。"),
          hero("……これは、高いなあ。ひとつでも欠けたら、買い戻せないや。")
        ] },
      { after: 54, title: "一等星のつくり方", hint: "足元の星をたどり、道の奥へ",
        ask: "霜を払っても光らない石がひとつ。磨かれた面が、割れて落ちている。",
        options: ["かけらを二つ並べる", "かけらを重ねて立てる"],
        notes: ["割れた石を二つ並べ、帰り道にふたつ星を残した。", "割れた石を重ねて立て、帰り道にひときわ明るい星を残した。"],
        lines: ({ first, ally }) => [
          narr(first ? "かけらを並べ、角度を少しずつ変える。やがて二つの光が寄り添い、同じ道を照らした。" : "大きなかけらに小さなかけらを立てかける。光が重なって、ひときわ明るい星になった。"),
          ally("これ、帰りに見つけたら絶対うれしいやつだ！", "……自分で置いた印なら、暗くても見分けがつく。", "ふふっ。帰り道に楽しみがひとつ増えたね。", "これで次に通る方も、足元を見失わずに済みますね。", "手を離しても光は消えない。指先についた霜を払い、また歩き出した。")
        ] }
    ],
    5: [
      { after: 4, title: "風待ちの鈴", hint: "水音の中で小さな鈴を探す",
        ask: "二つの鈴が、水辺の風を受けて揺れている。『風がやむまで、行き先をひとつ教えます』",
        options: ["灯火の鈴を鳴らす", "下り階段の鈴を鳴らす"],
        notes: ["灯火の鈴を選んだ。風のある間だけ、進む方角を教えてくれる。", "階段の鈴を選んだ。風のある間だけ、進む方角を教えてくれる。"],
        lines: ({ first, ally }) => [
          narr("りん。水に浮かぶ花びらが、" + (first ? "灯火" : "下り階段") + "の印の下に集まった。かすかな風が、行く手を指す。"),
          ally("風が吹いてるうちは、方角がわかるんだ！　こっちだよ！", "……風がやむまで、進む方角を確かめておこう。", "道に迷っても、風のあるうちは方角がわかるね。", "風のある間だけ、進む方角がわかるようです。", "風がやむまで、進む方角を確かめながら歩こう。")
        ] },
      { after: 12, title: "裏返しの矢印", hint: "風の行方をたどる",
        notes: ["風がやんだ。水面に落ちた矢印は、紐を刃物で切られていた。"],
        lines: ({ ally, hero, flags }) => [
          narr("風がやみ、花びらが散る。水面に、矢印を刻んだ木札が裏返しに浮いていた。"),
          ally("あれっ、紐がばっさり切れてる！　ここ、刃物の跡だ。", "紐の切り口が揃ってる。……刃物だ。", "紐の先がまっすぐだね。誰かが刃物で切ったのかな。", "紐がきれいに切れています。刃物を使った跡です。", "札を結んでいた紐には、刃物で断った跡がある。"),
          hero(flags["story:senior:stopped"] ? "……あの時、どうしてもここで引き返してほしかったんだね。" : "誰かが、道しるべを外してる……？　階段の近くは特に気をつけよう。")
        ] }
    ],
    6: [
      { after: 4, title: "凍った帰り鈴", hint: "水音の切れ間に耳を澄ます",
        notes: ["鈴に張りついた氷を温めた。『二度鳴ったら、最後の一人を待て』。"],
        lines: ({ ally, flags, hero }) => [
          narr("水音の切れ間に、ちり、と氷のこすれる音。小さな真鍮の鈴が、紐ごと凍りついている。"),
          ally("よし、両手で包んで……ほら、少しずつ溶けてきた！", "……少し、手を貸して。体温で溶かせそうだ。", "冷たかったねえ。もうちょっと、手の中で温まってて。", "割らずに溶かしましょう。こうして両手で包めば……。", "手の中で温めると、氷の下から小さな札が現れた。"),
          hero(flags["trail:1:2"] ? "『二度鳴ったら、最後の一人を待て』……あの森の、丸っこい字だ。" : "『二度鳴ったら、最後の一人を待て』……帰り鈴っていうんだね。")
        ] },
      { after: 12, title: "四文字の余白", hint: "鈴を温めながら、もう少し歩く",
        notes: ["小さな札に『おかえり』と刻み、帰る人のために鈴を結び直した。"],
        lines: ({ ally, flags, hero }) => [
          narr("最後のひとしずくが落ちた。りん、と一度。" + (flags["trail:1:first"] ? "あの森でやったように、かかとで二度、床を鳴らす。" : flags["trail:1:1"] ? "あの森でそうしたように、息をひそめて待つ。" : "立ち止まり、耳を澄ます。") + "……りん。遅れて、もう一度。"),
          ally("裏にも字がある！　……『待たせてごめん』。その先は、空っぽだ。", "裏には『待たせてごめん』。……返事を書くところが空いてる。", "『待たせてごめん』……ねえ、下にまだひと言、書けそうだよ。", "『待たせてごめん』……返事を書く余白が、まだありますね。", "裏には『待たせてごめん』。その下に、ひと言ぶんの余白。"),
          hero("遅くなった人に、最初に言うことなら決まってるよ。"),
          narr("『おかえり』。四文字を刻み、鈴を結び直した。" + (flags["trail:4:3"] ? flags["trail:4:first"] ? "帰り道で、あのふたつ星が待っている。" : "帰り道で、あの一等星が待っている。" : "帰る人の手が、ちゃんと届く高さに。"))
        ] }
    ]
  };

  const narr = text => ({ who: "narration", text });
  const floor = () => fieldFloorNumber(fieldState.area, fieldState.floor);
  function progress(n) {
    let done = 0;
    while (done < episodes[n]?.length && fieldState.flags[`trail:${n}:${done + 1}`]) done++;
    return done;
  }
  // 各階の選択は一度だけ。第一選択肢を取った時の印を、後の階や記録でも参照する。
  const choice = n => !!fieldState.flags[`trail:${n}:first`];

  // 方角だけを一時表示する。ランダム生成・扉の開閉に追従し、踏破マップには書き込まない。
  let bearingCache;
  function windHint() {
    const a = fieldArea(), p = fieldPlayerTile(), lamp = choice(5);
    const key = [p.tx, p.ty, lamp, ...a.objects.filter(o => o.kind === "door").map(fieldDoorOpen)].join();
    if (bearingCache?.area === a && bearingCache.key === key) return bearingCache.hint;
    const target = a.objects.find(o => lamp ? o.kind === "save" : o.kind === "stairs" && o.dir === "down");
    const label = lamp ? "灯火" : "下り階段";
    const directions = { up: "北", right: "東", down: "南", left: "西" };
    const queue = [p], visited = new Set([p.ty * a.w + p.tx]);
    let hint = "風が途切れた。少し歩いてみよう";
    for (let i = 0; target && i < queue.length; i++) {
      const cell = queue[i];
      if (Math.abs(cell.tx - target.tx) + Math.abs(cell.ty - target.ty) <= (lamp ? 1 : 0)) {
        hint = cell.dir ? label + "への風　" + directions[cell.dir] + "へ進む" : (lamp ? "灯火はすぐそば。正面から調べる" : "下り階段に着いた");
        break;
      }
      for (const [dir, d] of Object.entries(FIELD_DIRS)) {
        const tx = cell.tx + d.dx, ty = cell.ty + d.dy, id = ty * a.w + tx;
        if (visited.has(id) || !fieldCanEnter(a, tx, ty)) continue;
        if (["E", "B", "<"].includes(fieldTileAt(a, tx, ty))) continue;
        visited.add(id);
        queue.push({ tx, ty, dir: cell.dir || dir });
      }
    }
    bearingCache = { area: a, key, hint };
    return hint;
  }
  function current() {
    const n = floor(), events = episodes[n]; if (!events) return null;
    const done = progress(n), episode = events[Math.min(done, events.length - 1)];
    const hint = done === events.length ? "" : n === 5 && done === 1 ? windHint() : episode.hint;
    let walked=0;
    if(done<events.length){
      for(let i=1; i<=episode.after; i++){
        if(fieldState.flags[`trail:${n}:walk:${i}`]){walked=i;break;}
      }
    }
    const remaining=done<events.length?episode.after-walked:null;
    return { title: episode.title, hint, done, total: events.length, remaining, walkFraction:walked/episode.after };
  }
  function records() {
    const list = [];
    for (const [n, events] of Object.entries(episodes)) {
      for (const event of events.slice(0, progress(n))) {
        list.push({ phase: events.indexOf(event), floor: Number(n), title: event.title, text: event.notes[choice(n) ? 0 : 1] || event.notes[0] });
      }
    }
    return list;
  }
  // One versioned boolean per completed page. Keep the voice and the clues as
  // heard at the time, even if the party changes or a rescue is completed later.
  const branches = ["a1-herb-girl", "story-6f-rescue-safe", "story:rescue:accepted",
    "story:senior:stopped", "trail:1:1", "trail:1:2", "trail:1:first", "trail:4:3", "trail:4:first"];
  function cast(n, phase) {
    const members = storyCompanionMembers();
    const member = members.length ? members[(n - 1 + phase) % members.length] : null;
    const kotama = getParty().some(c => c.id === "kotama" && c.hp > 0);
    const voice = member && (KotamaPersonality.profileOf(member)?.id || KotamaPersonality.jobDefaults[member.id]);
    const tone = [6,11,12].includes(voice) ? 3 : [1,3,7].includes(voice) ? 0 : [5,9].includes(voice) ? 2 : 1;
    const mask = branches.reduce((bits, key, i) => fieldState.flags[key] ? bits | (1 << i) : bits, Number(kotama) << branches.length);
    return { member: member?.id || "", tone, mask };
  }
  function sceneLines(n, event, first, {member, tone, mask}) {
    const kotama = mask & (1 << branches.length);
    const flags = Object.fromEntries(branches.map((key, i) => [key, !!(mask & (1 << i))]));
    const hero = text => kotama ? { who: "kotama", text } : null;
    function ally(lively, quiet, gentle, polite, alone) {
      if (!member) return narr(alone);
      const text = [lively, quiet, gentle, polite][tone];
      return { who: member, text, pose: ["P2", "P5", "P6", "P4", "P8", "P6"][n - 1] };
    }
    return event.lines({ first, ally, hero, flags }).filter(Boolean);
  }
  function recall(n, phase) {
    if (!Number.isInteger(phase) || phase < 0 || phase >= progress(n)) return null;
    const event = episodes[n][phase], first = choice(n);
    const prefix = `trail:${n}:${phase+1}:echo1:`;
    const saved = Object.keys(fieldState.flags).find(k => k.startsWith(prefix) && fieldState.flags[k]);
    const [mask,tone,member] = saved?.slice(prefix.length).split(":") || [];
    const snapshot = saved ? {mask:Number(mask), tone:Number(tone), member} : cast(n, phase);
    const lines = sceneLines(n, event, first, snapshot);
    if (event.ask) lines.unshift(narr(event.ask), {who:"answer",text:event.options[first ? 0 : 1]});
    return {lines, saved:!!saved};

  }
  function heading(dlg, n, phase, title) {
    const banner = document.createElement("div");
    banner.className = "trail-heading";
    banner.innerHTML = '<span class="trail-mark" aria-hidden="true"><svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="24" cy="8" r="3"/><path d="M24 11c-6 0-10 6-10 12 0 5-2 8-4 10l1 2h26l1-2c-2-2-4-5-4-10 0-6-4-12-10-12ZM17 23q0-5 4-7M13 30h22M20 38q4 7 8 0"/><path d="m24 23 3 3-3 3-3-3z" fill="currentColor" stroke="none"/></svg></span><span class="trail-chapter"></span><strong></strong>';
    banner.querySelector(".trail-chapter").textContent = "帰り鈴　" + n + "F　" + (phase === 0 ? "前編" : phase === episodes[n].length - 1 ? "後編" : "中編");
    banner.querySelector("strong").textContent = title;
    dlg.dataset.trail = n;
    dlg.prepend(banner);
    return banner;
  }
  // The signal travels down both sides while the first line is being typed.
  function illuminate(dlg) {
    if (reducedCityMotion()) return;
    const ns="http://www.w3.org/2000/svg", frame=document.createElementNS(ns,"svg");
    frame.setAttribute("viewBox","0 0 960 600");
    frame.setAttribute("preserveAspectRatio","none");
    frame.setAttribute("aria-hidden","true");
    frame.classList.add("trail-frame");
    for (const side of [1,-1]) {
      for (const kind of ["rule","star"]) {
        const edge=document.createElementNS(ns,"path");
        edge.setAttribute("d","M480 10H906Q932 10 932 28L950 46V554L932 572Q932 590 906 590H480");
        if(side<0)edge.setAttribute("transform","translate(960,0) scale(-1,1)");
        edge.setAttribute("vector-effect","non-scaling-stroke");
        edge.setAttribute("pathLength","100");
        edge.classList.add("trail-"+kind);
        frame.append(edge);
      }
    }
    dlg.append(frame);
    return frame;
  }
  function clearMovement() {
    fieldInput.keys.clear();
    fieldInput.pad.clear();
    fieldInput.tap = null;
  }
  async function play(n, phase, event, counterKey) {
    const flags = fieldState.flags, dlg = $("field-dialog"), id = `trail:${n}:${phase + 1}`;
    fieldState.lock = true;
    clearMovement();
    let banner, frame;
    try {
      banner = heading(dlg, n, phase, event.title);
      if (event.ask) frame=illuminate(dlg);
      const first = event.ask ? (await fieldAsk(event.ask, event.options)) === 0 : choice(n);
      if (flags !== fieldState.flags || !fieldIsActive() || floor() !== n) return;
      const snapshot = cast(n, phase);
      STORY_SCENES[id] = { once: true, lines: sceneLines(n, event, first, snapshot) };
      if (!await fieldPlayScene(id)) return;
      if (first && event.ask) flags[`trail:${n}:first`] = true;
      flags[`${id}:echo1:${snapshot.mask}:${snapshot.tone}:${snapshot.member}`] = true;
      delete flags[counterKey];
      fieldEmit("trail", current());
      persistAutoSave();
    } finally {
      delete STORY_SCENES[id];
      frame?.remove();
      banner?.remove();
      delete dlg.dataset.trail;
      if (flags === fieldState.flags && fieldIsActive() && floor() === n) {
        fieldDialogShow(false);
        clearMovement();
        fieldState.lock = false;
      }
    }
  }

  // field:step は草むらで同一ターンに2回通知される。重複を除き、戦闘の判定後にだけ開始する。
  // 旗は既存セーブが保持する true 値のみ。次の場面までの歩数は階ごとに1キーだけ残す。
  let lastTurn = -1, afterTalk = -1;
  function freeToTalk() {
    return fieldIsActive() && !fieldState.lock && !fieldState.mapOpen && !fieldDialogAdvance && !fieldDialogTyping &&
      !fieldChoiceState && !fieldFirstIntroActive() && !fieldModalOpen();
  }
  document.addEventListener("field:dialog:close", () => { afterTalk = fieldState.turn + 3; });
  document.addEventListener("field:enter", () => { afterTalk = -1; lastTurn = -1; });
  document.addEventListener("field:step", () => {
    const turn = fieldState.turn, n = floor(), phase = progress(n), event = episodes[n]?.[phase];
    if (!event || turn === lastTurn || !freeToTalk()) return;
    lastTurn = turn;
    const flags = fieldState.flags, key = `trail:${n}:walk:`;
    let count = 1;
    for (let i = 1; i <= event.after; i++) {
      if (!flags[key + i]) continue;
      delete flags[key + i];
      count = Math.min(i + 1, event.after);
      break;
    }
    flags[key + count] = true;
    fieldEmit("resonance", {});
    if (count < event.after || turn < afterTalk) return;
    queueMicrotask(() => {
      if (turn !== fieldState.turn || flags !== fieldState.flags || n !== floor() || phase !== progress(n) || !freeToTalk()) return;
      play(n, phase, event, key + count).catch(error => console.warn("[field] 帰り鈴の再生を中断しました", error));
    });
  });
  return Object.freeze({ current, records, recall });
})();
