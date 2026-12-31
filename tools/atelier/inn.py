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
    return npc.replace("  function paint() {",js.replace('__TALES__',literal(choices))+'\n  function paint() {'),scene,script,html
