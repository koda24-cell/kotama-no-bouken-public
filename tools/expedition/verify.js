async () => {
  const log = [], wait=ms=>new Promise(r=>setTimeout(r,ms)), check=(bool,msg)=>{if(!bool)throw Error(msg+" "+JSON.stringify({f:fieldFloorKey(),...fieldPlayerTile(),step:fieldState.steps,locked:fieldState.lock,trail:KotamaTrail.current(),line:$("field-dialog").innerText}))};
  const lines = [], calls=[];
  document.addEventListener("field:dialog:line",e=>{lines.push(e.detail);});
  document.addEventListener("field:trail",e=>calls.push(e.detail));
  const at=()=>[fieldState.area,fieldState.floor,fieldPlayerTile().tx,fieldPlayerTile().ty];
  function position(n,expedition=1) {
    fieldState.area = n<=3?1:2;
    fieldState.floor=(n-1)%3;
    fieldState.expedition=expedition;
    fieldState.positioned=false;
    fieldState.flags['floor:'+fieldFloorKey()]=true;
    fieldPlaceAtStart();fieldState.turn=0;
    fieldState.foes=[];fieldState.steps=0;fieldState.walked=0;fieldState.nextEncounter=1000;
    fieldState.triggerTile="";
    fieldState.lock=false;
    fieldUpdateVision(true);
    fieldEmit("enter",{area:fieldState.area,floor:fieldState.floor});
  }
  function restore(){
    const save=fieldSerialize(), old=at();
    check(KotamaReleaseScope.saveAllowed({field:save}),"scope");
    fieldDeserialize(JSON.parse(JSON.stringify(save)));
    check(JSON.stringify(old)===JSON.stringify(at()),"coordinate drift");
    fieldEmit("enter",{area:fieldState.area,floor:fieldState.floor});
  }
  async function clear(choice=1){
    const start=performance.now();
    while(fieldState.lock || fieldDialogTyping || fieldChoiceState || fieldDialogAdvance){
      if(performance.now()-start>11000)check(false,"dialog timeout");
      if(fieldChoiceState)fieldChoiceState.done(choice);
      else if(fieldDialogTyping || fieldDialogAdvance) fieldActionPressed();
      else await wait(25);
      for(let i=0;i<8;i++)await Promise.resolve();
    }
  }
  async function step(d){
    check(!fieldState.lock,"stepping while locked");
    check(fieldTryStep(fieldArea(),d),"blocked "+d);
    await Promise.resolve();
  }
  function path(target) {
    const a=fieldArea(), p=fieldPlayerTile(),q=[{...p,ds:[]}],seen=new Set([p.tx+","+p.ty]);
    for (let i=0;i<q.length;i++) {
      const cur=q[i];
      if(target(cur.tx,cur.ty))return cur.ds;
      for(const [dir,d] of Object.entries(FIELD_DIRS)) {
        const tx=cur.tx+d.dx,ty=cur.ty+d.dy,pos=tx+","+ty;
        if(!fieldCanEnter(a,tx,ty)||seen.has(pos))continue;
        seen.add(pos);q.push({tx,ty,ds:cur.ds.concat(dir)});
      }
    }
    throw Error("no path")
  }
  function route() {
    const a=fieldArea(),t=a.objects.find(o=>o.kind==="gate"||(o.kind==="stairs"&&o.dir==="down"));
    return path((x,y)=>x===t.tx&&y===t.ty).slice(0,-1);
  }
  window.kotamaAdminEncounterSettings={disableRandom:true};
  const flags0={...fieldState.flags};
  const fresh=async n=>{fieldState.flags={...flags0};position(n);};
  await fresh(1);
  check(!fieldTryStep(fieldArea(),"left"),"wall");
  check(!Object.keys(fieldState.flags).some(k=>k.startsWith("trail:")),"false step");
  for(let i=0;i<3;i++){await step("up");check(!fieldState.lock,"too soon")}
  restore();await step("up");
  check(fieldState.lock && $("field-dialog").dataset.trail==="1","missing first beat");
  await clear(0);
  check(KotamaTrail.records().length===1 && fieldState.flags["trail:1:first"],"choice");
  restore();
  const guard=fieldArea().objects.find(o=>o.id==="story-6f-guard");
  let met=false;
  for(const d of path((x,y)=>Math.abs(x-guard.tx)+Math.abs(y-guard.ty)===1)) {
    await step(d);
    if(fieldState.lock){await clear(0);if(fieldState.flags["story:guard:accepted"]){met=true;break;}}
  }
  check(met && fieldState.flags["story-6f-guard-request"],"missing guard");
  restore();
  for(const d of route()){
    await step(d);if(fieldState.lock)await clear();
    if(KotamaTrail.current().done===2)break;
  }
  check(KotamaTrail.current().done===2,"after guard");
  log.push(["guard",at(),KotamaTrail.records().map(x=>x.title)]);
  restore();
  for(const d of route()) {await step(d);if(fieldState.lock)await clear()}
  check(calls.length===3,"third beat");
  for(const option of [0,1]){
    lines.length=0;calls.length=0;
    fieldState.flags={...flags0};
    state.party=option===0 ? ["kotama","healer","knight","mage"]:["kotama"];
    for(let n=1;n<=6;n++) {
      position(n,option+1);
      const dirs=route();
      let events=[];
      for(let i=0;i<dirs.length;i++) {
        await step(dirs[i]);
        if(!fieldState.lock)continue;
        const trail=$("field-dialog").dataset.trail;
        if(trail)events.push([i+1,KotamaTrail.current().title]);
        await clear(trail ? option : 1);
        if(trail){restore();if(n===5&&events.length===1)events.push(["wind",KotamaTrail.current().hint]);}
        if(KotamaTrail.current().done===KotamaTrail.current().total)break;
      }
      check(KotamaTrail.current().done===KotamaTrail.current().total,"not complete on main path");
      log.push([option,n,dirs.length,events]);
    }
    check(calls.length===15,"wrong number of events");
    check(KotamaTrail.records().length===15,"wrong number of records");
    check(!lines.find(x=>x.sceneId.startsWith("trail:")&&!["narration",...state.party].includes(x.speakerId)),"absent speaker");
    const ending=lines.find(x=>x.sceneId==="trail:6:2").text;
    check(ending.includes(option===0?"かかと":"息をひそめて"),"wrong ending");
    log.push(["ending",ending]);
    fieldLeaveToHome("帰還");
    const stored =JSON.parse(localStorage.getItem("fantasyRpgSave"));
    check(stored?.field?.flags["trail:6:2"],"autosave missing");
    fieldDeserialize(stored.field);
    check(KotamaTrail.records().length===15,"lost records");
    showScreen("field");
  }
  state.party=["kotama","knight"];getCharacter("knight").hp=0;
  await fresh(6);lines.length=0;
  for(const d of route()){
    await step(d);if(fieldState.lock)await clear();
    if(KotamaTrail.current().done===2)break;
  }
  check(lines.every(l=>l.speakerId!=="knight"),"defeated companion");
  check(!lines.find(l=>l.text.includes("あの森")),"wrong prior story when starting on 6F");
  log.push(["6F first",KotamaTrail.records().length]);
  return log;
}
