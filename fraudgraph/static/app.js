"use strict";
const $ = id => document.getElementById(id);
const pct = n => (n*100).toFixed(1)+"%";
let report, selected=null;
const money = n => (n/100).toFixed(2)+" synthetic units";
function element(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function svg(tag,attrs){const e=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);return e;}
function graph(c){
  const root=$("graph");root.replaceChildren();
  const defs=svg("defs",{});
  for(const [id,color] of [["prior","#62798b"],["current","#ffc08b"]]){
    const marker=svg("marker",{id,viewBox:"0 0 10 10",refX:9,refY:5,markerWidth:6,markerHeight:6,orient:"auto-start-reverse"});
    marker.append(svg("path",{d:"M 0 0 L 10 5 L 0 10 z",fill:color}));defs.append(marker);
  }
  root.append(defs);
  const pairs=[...c.prior_edges,c],others=[...new Set(pairs.flatMap(e=>[e.sender,e.receiver]))].filter(x=>x!==c.sender&&x!==c.receiver);
  const points=new Map([[c.sender,[220,185]],[c.receiver,[420,185]]]);
  others.forEach((id,i)=>{const angle=2*Math.PI*i/others.length-Math.PI/2;points.set(id,[320+255*Math.cos(angle),185+125*Math.sin(angle)]);});
  pairs.forEach((e,i)=>{const [x1,y1]=points.get(e.sender),[x2,y2]=points.get(e.receiver);const dx=x2-x1,dy=y2-y1,m=Math.hypot(dx,dy),end=i===pairs.length-1;
    root.append(svg("line",{x1:x1+dx/m*22,y1:y1+dy/m*22,x2:x2-dx/m*24,y2:y2-dy/m*24,stroke:end?"#ffc08b":"#62798b","stroke-width":end?4:2,"marker-end":"url(#"+(end?"current":"prior")+")"}));});
  points.forEach(([x,y],id)=>{const current=id===c.sender||id===c.receiver;root.append(svg("circle",{cx:x,cy:y,r:20,fill:current?"#244349":"#263747",stroke:current?"#74ded0":"#62798b","stroke-width":2}));const label=svg("text",{x,y:y+34,fill:"#eaf1f7","font-size":12,"text-anchor":"middle"});label.textContent=id;root.append(label);});
}
function show(c){
  selected=c.tx_id;$("case-title").textContent=c.tx_id;$("case-meta").textContent=c.sender+" → "+c.receiver+" · "+money(c.amount_cents)+" · minute "+c.minute+" · "+(c.flagged?"Flagged":"Not flagged");
  $("case-score").textContent=pct(c.explanation.score);
  graph(c);
  const factors=$("factors");factors.replaceChildren();
  const max=Math.max(0.001,...c.explanation.contributions.map(x=>Math.abs(x.logit_contribution)));
  c.explanation.contributions.forEach(f=>{const row=element("div",undefined,"factor");row.append(element("span",f.feature.replaceAll("_"," ")));const meter=element("meter");meter.max=max;meter.value=Math.abs(f.logit_contribution);meter.setAttribute("aria-label",f.feature+" contribution magnitude");row.append(meter,element("span",(f.logit_contribution>=0?"+":"")+f.logit_contribution.toFixed(3)));factors.append(row);});
  $("audit").textContent="Intercept: "+c.explanation.intercept.toFixed(3)+" · logit: "+c.explanation.logit.toFixed(3)+" · synthetic reference label: "+c.synthetic_label;
}
function filter(){
  if(!report)return;
  const q=$("search").value.trim().toLowerCase(),flag=$("flags").checked;
  const filtered=report.cases.filter(c=>(!flag||c.flagged)&&[c.tx_id,c.sender,c.receiver].some(v=>v.toLowerCase().includes(q)));
  $("count").textContent=filtered.length+" matching cases";
  const list=$("cases");list.replaceChildren();
  if(!filtered.length){selected=null;$("case-title").textContent="No matching case";$("case-meta").textContent="";$("case-score").textContent="";$("graph").replaceChildren();$("factors").replaceChildren();$("audit").textContent="";return;}
  const active=filtered.find(c=>c.tx_id===selected)||filtered[0];show(active);
  filtered.forEach(c=>{const b=element("button",undefined,"case-row");b.type="button";b.setAttribute("aria-pressed",String(c.tx_id===selected));const label=element("span",c.tx_id);label.append(element("small",c.sender+" → "+c.receiver));b.append(label,element("strong",pct(c.explanation.score)));b.onclick=()=>{show(c);list.querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed",String(x===b)));};list.append(b);});
}
async function start(){try{const r=await fetch("/api/cases");if(!r.ok)throw Error("Data unavailable");report=await r.json();$("total").textContent=report.cases.length;$("flagged").textContent=report.cases.filter(c=>c.flagged).length;$("threshold").textContent=pct(report.threshold);$("f1").textContent=report.evaluation.test.f1.toFixed(3);$("search").addEventListener("input",filter);$("flags").addEventListener("change",filter);filter();}catch(e){$("error").textContent="Could not load the synthetic casebook.";}}
start();

let communityRequest, source;
async function explore(){
  if(!source)return;
  const form=$("community-form");
  if(!form.reportValidity())return;
  communityRequest?.abort();
  const controller=new AbortController();communityRequest=controller;
  $("community-apply").disabled=true;$("community-status").textContent="Loading selected historical window…";
  $("community-results").hidden=true;
  try{
    const query=new URLSearchParams({cutoff:$("cutoff").value,window:$("window").value});
    const response=await fetch("/api/communities?"+query,{signal:controller.signal});
    if(!response.ok)throw Error("Request rejected");
    const data=await response.json();
    if(communityRequest!==controller)return;
    $("window-count").textContent=data.window_transaction_count;
    $("account-count").textContent=data.account_count;
    $("group-count").textContent=data.communities.length;
    const rows=$("community-rows");rows.replaceChildren();
    for(const group of data.communities){
      const tr=element("tr");
      for(const v of [group.account_count,group.transactions,money(group.amount_cents),group.distinct_directed_edges,pct(group.density)])tr.append(element("td",v));
      const td=element("td"),details=element("details");details.append(element("summary","View "+group.account_count+" IDs"),element("p",group.members.join(", "),"member-list"));td.append(details);tr.append(td);rows.append(tr);
    }
    if(!data.communities.length){const td=element("td","No multi-account groups in this window.");td.colSpan=6;const tr=element("tr");tr.append(td);rows.append(tr);}
    $("community-status").textContent="Window ("+(data.cutoff_minute-data.window_minutes)+", "+data.cutoff_minute+"] · "+data.communities.length+" groups";
    $("source-hash").textContent="Verified synthetic "+source.source+" · SHA-256 "+source.sha256;
    $("community-results").hidden=false;
  }catch(e){if(e.name!=="AbortError"&&communityRequest===controller)$("community-status").textContent="Unable to load historical window.";}
  finally{if(communityRequest===controller)$("community-apply").disabled=false;}
}
$("community-form").addEventListener("submit",e=>{e.preventDefault();explore();});
(async()=>{try{const response=await fetch("/api/source");if(!response.ok)throw Error();source=await response.json();$("cutoff").max=source.last_minute;$("cutoff").value=source.last_minute;await explore();}catch(e){$("community-status").textContent="Unable to load source.";}})();
