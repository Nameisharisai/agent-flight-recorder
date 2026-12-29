"use strict";
const $=id=>document.getElementById(id);
function node(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);if(cls)e.className=cls;return e;}
async function json(url,options){const r=await fetch(url,options);if(!r.ok)throw new Error("Request failed ("+r.status+"): "+(await r.text()).slice(0,500));return r.json();}
function timeline(id, trace, report){
  const box=$(id);box.replaceChildren();
  const bad=new Set(report.violations.map(x=>x.event_index));
  trace.events.forEach((ev,i)=>{const e=node("div",undefined,"event"+(bad.has(i)?" bad":""));e.append(node("small",ev.offset_ms+" ms · "+ev.kind),node("b",ev.label));box.append(e);});
}
function metric(name,value,detail){const d=node("div",undefined,"metric");d.append(node("small",name),node("strong",value),node("p",detail));return d;}
function render(data,result){
  const gate=$("gate");gate.className="gate"+(result.gate==="PASS"?"":" block");
  gate.replaceChildren(node("span","RELEASE GATE"),node("strong",result.gate),node("small",result.gate==="PASS"?"Contract passed":"Review findings before release"));
  $("scenario").textContent=data.baseline.scenario;
  const metrics=$("metrics");metrics.replaceChildren();
  for(const [key,label,unit] of [["tokens","Token usage"," tokens"],["latency_ms","Execution latency"," ms"]]){
    const m=result.changes[key],delta=m.delta>0?"+"+m.delta:String(m.delta);
    metrics.append(metric(label,m.candidate.toLocaleString()+unit,"Baseline "+m.baseline.toLocaleString()+unit+" · Δ "+delta+unit));
  }
  const findings=[...result.baseline.violations.map(v=>({...v,source:"Baseline"})),...result.candidate.violations.map(v=>({...v,source:"Candidate"})),...result.regressions.map(v=>({...v,source:"Comparison"}))];
  metrics.append(metric("Gate findings",findings.length,"Policy breaches + regressions"));
  timeline("baseline",data.baseline,result.baseline);timeline("candidate",data.candidate,result.candidate);
  const list=$("findings");list.replaceChildren();
  if(!findings.length)list.append(node("p","No violations or regressions."));
  findings.forEach(f=>{const e=node("div",undefined,"finding");e.append(node("code",f.source.toUpperCase()+" · "+f.code),node("p",f.message));list.append(e);});
}
async function run(){
  $("error").textContent="";$("run").disabled=true;
  try{const data=JSON.parse($("data").value);const result=await json("/api/compare",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});render(data,result);}
  catch(e){$("error").textContent=e.message;$("gate").className="gate block";$("gate").replaceChildren(node("span","RELEASE GATE"),node("strong","ERROR"),node("small","Invalid or unavailable comparison"));}
  finally{$("run").disabled=false;}
}
async function demo(){try{$("data").value=JSON.stringify(await json("/api/demo"),null,2);await run();}catch(e){$("error").textContent=e.message;}}
$("demo").addEventListener("click",demo);$("run").addEventListener("click",run);
$("upload").addEventListener("change",async e=>{const f=e.target.files[0];if(!f)return;if(f.size>2_000_000){$("error").textContent="Import limit: 2 MB.";return;}$("data").value=await f.text();await run();});
demo();
