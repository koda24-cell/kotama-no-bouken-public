    const progress=$("home-chapter-progress"),purpose=townMissionPurpose(areaNumber);
    progress.textContent=`到達フロア ${visited} / ${area.floors.length}`;
    const trail=document.createElement("span");
    trail.className="city-trail";
    trail.setAttribute("aria-hidden","true");
    area.floors.forEach((_,i)=>{
      const stop=document.createElement("i");
      if(fieldState.flags[`floor:${areaNumber}-${i}`])stop.className="visited";
      trail.append(stop);
    });
    const objective=document.createElement("span");
    objective.className="city-purpose";objective.textContent=purpose;
    progress.append(trail,objective);
    progress.title=purpose;
