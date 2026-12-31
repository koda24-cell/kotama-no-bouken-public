"""New inn dialogue. Only Noel translates the concierge's chimes."""
import json

intro=[
 {"mood":"normal","text":"ふぁ……。いらっしゃい。ここ、宿屋の陽だまり荘。わたしはノエル。で、この子は……"},
 {"owl":True,"text":"チリリッ。カチ、カチン！"},
 {"mood":"worried","text":"……はいはい。『夜番のトキ。朝も働いております』だって。マギ人形の言葉、なぜかわたしにしか通じないんだよねぇ。"},
 {"mood":"normal","text":"ひと晩眠れば、みんなのＨＰとＳＰが戻るよ。荷物も預かるから……重いの、もう降ろしちゃいな。"},
 {"owl":True,"text":"キィ、コトン。チリン！"},
 {"mood":"happy","text":"あ、もう鍵を出してくれたの？　……これから何度も帰ってきてくれるでしょ。記念に、初めの一泊は無料。ね、もう寝よ？"}
]
idle=["ふぁ……。トキ、お客さんが来たら起こし……あ、いた。","……毛布が一枚増えてる。わたし、ここで寝ないってば。","チリン、って一回ならお茶。二回なら……わたしへのお説教。"]
greet=["……おかえりぃ。鍵？　うん、今……あ、もうトキが持ってる。","ひと休みしてく？　……わたしも、ちょうどそのつもり。","おかえり。今日は窓ぎわの部屋、空いてるよ。……あそこ、よく眠れるんだぁ。"]
stories=[
 {"lead":"……あのね。今朝、枕元に目覚ましが三つも並んでたの。","prompt":"チリリッ、カチン！　……『四つです』だって。ねぇ、ひとつ、もらってくれない？",
  "options":[["ひとつ借りようかな","あ、トキが首振ってる。……『お客様には、私が起こしに行きます』。きみ、ほんと働くねぇ。"],["四つ目はどこに？","……え。トキ、自分を数えてたの？　それは……貸せないなぁ。わたしが起きられなくなるもん。"]]},
 {"lead":"……ちょっと、声、落として。今ね、トキがやっと眠ったとこ。","prompt":"あ、片目だけ開けた。……今のうちに、何かしてあげよっか。",
  "options":[["小さな毛布を掛けよう","……ふふ。羽の先まで、ぴしっと畳み直してる。寝てるときまで几帳面なんだから。"],["代わりに帳場に立とう","……チリ、って。『二人なら任せます』だって。うん……今日はわたし、起きてるよ。"]]}
]
def literal(a):return json.dumps(a,ensure_ascii=False,separators=(',',':'))
def inject(npc,scene,script,html,choices,js):
    old="ようこそ。旅の疲れを癒していってください。"
    def span(s,l,r,val):
        a=s.index(l)+len(l)
        return s[:a]+val+s[s.index(r,a):]
    scene=span(scene,"  const intro=", ";\n  const smithIntro=",literal(intro))
    scene=span(scene,"    inn:",",\n    training:",literal(idle))
    scene=scene.replace('if(greetings[s])document','if(s!=="inn"&&greetings[s])document')
    start=script.index(' inn:["'+old)
    script=script[:start]+' inn:'+literal(greet)+','+script[script.index('\n shop:[',start):]
    html=html.replace(old,greet[0])
    npc=npc.replace('["'+old+'","元気そうで何よりです。","疲れたときは無理をしないでくださいね。"]',literal([greet[0],"この子、夜番のトキ。わたしの分まで、よく働くんだぁ。","……無理はだめだよ。わたしも、もう少しだけ休むから。"]))
    choices['miruka']=choices.pop('milka')
    for char,leads in {
       'miruka':['お主、ちいと知恵を貸さぬか。明日は仕入れで店を空けるのじゃ。','ほう、その袋……まだずいぶんと余裕があるようじゃの。'],
       'smith':['しーっ、ちょいと耳を貸しな。うちにゃ、もう一人、腕のいい鍛冶屋がいてな。','おおい、こっちこっち！　今ちょうど、いいものを用意したんだ。']
    }.items():
        for card,lead in zip(choices[char],leads):card["lead"]=lead
    choices['noel']=stories
    return npc.replace("  function paint() {",js.replace('__TALES__',literal(choices))+'\n  function paint() {'),scene,script,html
