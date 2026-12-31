"""Dialogue-only substitutions for the 星屑 shopkeeper and the smith.

The script's NPC identifier is miruka. 行商人ロッコ (merchant) belongs to
the field storyline and is unrelated. Neither narration nor transaction
messages are spoken by these actors.
"""

# The first of each set of three follows the existing 「〇〇隊の皆さん、」.
# Expressions stay in normal → happy → worried order.
_MILKA = (
    ("いらっしゃい！ 必要なものをゆっくり選んでね。", "この店で一番よく出るもの、何だと思う？"),
    ("また来てくれてうれしいな！", "ふふん、わらわの笑顔じゃ！　一日に百は出るぞ。"),
    ("危ない場所へ行くなら、道具の確認を忘れないでね。", "……待てよ。ひとつも代金を取っておらぬ。道理で帳簿に載らぬわけじゃ。"),
)
_SMITH = (
    ("装備のことなら、相談に乗るぞ。", "俺はな、武器を渡す日より、そいつが工房に帰ってくる日のほうが楽しみでね。"),
    ("いい装備は旅の頼れる相棒になるぞ。", "ほら、この擦れた跡！　誰がどう握ってるか、名前を書くよりよっぽどよくわかる。"),
    ("傷んだ装備で無理をするんじゃないぞ。", "おっと、その手、マメができてるぞ。ははっ、先に手当てするのはこっちだな！"),
)
_WORKSHOP_INTRO = (
    ("よう、工房へようこそ。ここでは迷宮で手に入れた素材から武器を製作できるぞ。",
     "ようこそ、うちの工房へ！　迷宮で拾った素材を持ってきな。俺が武器に仕立てるよ。"),
    ("装備している武器は、必要な素材とゴールドを使って強化できる。出発前に確認していけよ。",
     "今装備してる武器は、素材とゴールドで強化できるぞ。手になじんだ一本は、長く使いたいもんな！"),
    ("素材が足りないときは、まず迷宮で探してみるんだ。無理なく少しずつ、装備を整えていこう。",
     "足りない素材は、次に迷宮へ行った時でいいさ。焦るこたぁない。火の番は俺に任せとけ！"),
)
_WORKSHOP_IDLE = (
    ("……炉の火は、今日もいい調子だな。", "おっ、湯が沸いた。鉄は熱いうちに、お茶はちょいと冷ましてな！"),
    ("焦らず、じっくり装備を見ていってくれ。", "……あったあった！　頭に乗っけたゴーグルを、また探しちまったよ。"),
    ("道具も人も、手入れが大切なんだぞ。", "足、疲れたろ？　そこの丸椅子、こっちに引いといたぞ。"),
)
_SHOP_GREETINGS = (
    ("いらっしゃいなのじゃ。掘り出し物、あるかもよ？", "よろず商会「星屑」へよう来たのう。店主のミルカじゃ。"),
    ("おう、来たのじゃな。何を探しておる？", "ふふん、やはりおぬしか。扉の鈴が鳴る前に、足音でわかったぞ。"),
    ("迷宮の必需品は揃っておるぞ。", "「帰還の書」は荷物の上にの。いざという時に、荷ほどきからでは困るじゃろ？"),
)
_WORKSHOP_GREETINGS = (
    ("よう、装備のことなら相談に乗るぞ。製作も強化も、任せてくれ。", "おう、いらっしゃい！　新しく打つかい？　それとも相棒を鍛え直すかい？"),
    ("おう、来たな。刃こぼれしてないか、見せてみろ。", "いいところに来たな！　ちょうど炉も俺も、あったまったとこだ。"),
    ("素材が揃ってりゃ、いい武器に仕上げてやるよ。", "荷物はそこへ、どんと置きな。俺と金床を支えてる床だ、遠慮はいらんぞ！"),
    ("迷宮帰りか。装備の手入れは大事だぞ。", "おっ、いい顔だ。ひと声かけてくれるだけで、もうひと仕事できそうだよ！"),
)


def _replace_lines(text, pairs):
    for old, new in pairs:
        if text.count(old) != 1:
            raise ValueError(f"Expected one dialogue line matching {old!r}")
        text = text.replace(old, new, 1)
    return text


def apply_voices(npc, scene, script, html):
    """Transform only the four baseline texts, without touching game logic."""
    npc = _replace_lines(npc, _MILKA + _SMITH)
    scene = _replace_lines(scene, _WORKSHOP_INTRO + _WORKSHOP_IDLE)
    script = _replace_lines(script, _SHOP_GREETINGS + _WORKSHOP_GREETINGS)
    html = _replace_lines(html, _WORKSHOP_GREETINGS[:1])
    return npc, scene, script, html


def apply_shop_fallback(shelf):
    """Optional fifth file for shop redraws that bypass rotateFacilityGreeting."""
    return _replace_lines(shelf, (
        ("いらっしゃい！ 今日はどんな用件かな？", "さて、今日は何をお探しかの？　わらわも一緒に選んでやろう。"),
    ))
