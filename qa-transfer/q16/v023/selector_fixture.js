'use strict';
// Disposable synthetic QA only. No patient data, clinical eligibility, dosing or writes.
// Times and thresholds are arbitrary fixture units; no production defaults.
function selectCorrectionFixtureV023(e,p) {
  const scope="SYNTHETIC_QA_ONLY";
  const result=(status,reason,anchors=null)=>({scope,status,reason,anchors,eligibleForClinicalUse:false,allowDose:false,allowWrite:false,autoApply:false,proposal:null});
  const reject=r=>result("UNKNOWN",r);
  const num=x=>Number.isSafeInteger(x)&&x>=0;
  const pos=x=>num(x)&&x>0;
  if(!e||e.scope!==scope||e.profile!=="qa-q16-fixture"||e.provenance!=="SYNTHETIC_FIXTURE")return reject("QA_SOURCE_REQUIRED");
  if(!p||p.scope!==scope||p.cobMaxPercent!==10||!["baselineCount","endpointCount","maxGap","maxAnchorLag","maxSpread","maxDrift","minDrop","maxPreviousIob","maxEndIob","maxCobMilliG"].every(k=>num(p[k]))||p.baselineCount<2||p.endpointCount<2||!pos(p.maxGap)||!pos(p.maxAnchorLag)||!pos(p.minDrop)||!pos(p.qaLowFloor)||!pos(p.confirmSpan)||!pos(p.confirmCount)||p.confirmCount<2)return reject("EXPLICIT_QA_POLICY_REQUIRED");
  const stamp=e.stamp;
  if(typeof stamp!=="string"||!/^qa-[a-z0-9-]+$/.test(stamp)||e.coverage!=="QA_FIXTURE_COMPLETE"||e.interference!== "QA_FIXTURE_NONE")return reject("COVERAGE_OR_CONTEXT_UNKNOWN");
  const s=e.injection, rows=e.points;
  if(!s||s.stamp!==stamp||s.confirmed!==true||s.purpose!=="CORRECTION"||s.insulin!=="RINFAST"||!num(s.t)||!Array.isArray(rows)||rows.length>10000)return reject("INVALID_FIXTURE");
  const seen=new Set();
  for(let i=0;i<rows.length;i++){
    const r=rows[i];
    if(!r||r.stamp!==stamp||r.quality!=="QA_VALID"||typeof r.id!=="string"||!/^qa-[a-z0-9-]+$/.test(r.id)||seen.has(r.id)||!num(r.t)||!pos(r.cgm)||!num(r.previousIob)||!num(r.totalIob)||r.totalIob<r.previousIob||!num(r.cobMilliG)||!num(r.cobPercent)||r.cobPercent>100||(i&&r.t<=rows[i-1].t))return reject("INVALID_EVIDENCE");
    seen.add(r.id);
  }
  const before=rows.filter(r=>r.t<s.t).slice(-p.baselineCount);
  const after=rows.filter(r=>r.t>s.t);
  const cleanFood=r=>r.cobPercent<=p.cobMaxPercent&&r.cobMilliG<=p.maxCobMilliG;
  const stable=a=>Math.max(...a.map(r=>r.cgm))-Math.min(...a.map(r=>r.cgm))<=p.maxSpread&&Math.abs(a.at(-1).cgm-a[0].cgm)<=p.maxDrift;
  const contiguous=a=>a.every((r,i)=>!i||r.t-a[i-1].t<=p.maxGap);
  if(before.length!==p.baselineCount||s.t-before.at(-1).t>p.maxAnchorLag||!contiguous(before))return reject("BASELINE_COVERAGE");
  if(!stable(before))return reject("BASELINE_NOT_STABLE");
  if(!before.every(r=>cleanFood(r)&&r.previousIob<=p.maxPreviousIob&&r.totalIob<=p.maxPreviousIob))return reject("BASELINE_RESIDUAL");
  if(!after.length||after[0].t-s.t>p.maxAnchorLag)return reject("POST_COVERAGE");
  // Reject lows across the entire supplied retrospective interval, not merely up to the first plateau.
  if([...before,...after].some(r=>r.cgm<p.qaLowFloor))return reject("LOW_CGM_IN_INTERVAL");
  const b=before.at(-1);
  let provisional=null, confirmed=null;
  let declineSeen=false, prior=b;
  for(let i=0;i<after.length;i++){
    const r=after[i];
    if(r.t-prior.t>p.maxGap)return reject("POST_GAP");
    if(!cleanFood(r)||r.previousIob>p.maxPreviousIob)return reject("POST_RESIDUAL");
    if(r.cgm<=b.cgm-p.minDrop)declineSeen=true;
    if(declineSeen&&i+1>=p.endpointCount){
      const w=after.slice(i+1-p.endpointCount,i+1);
      if(w.every(x=>x.cgm<=b.cgm-p.minDrop&&x.totalIob<=p.maxEndIob)&&stable(w)){
        if(!provisional)provisional={index:i,window:w};
      } else {
        provisional=null; confirmed=null;
      }
    }
    if(provisional){
      const tail=after.slice(provisional.index,i+1);
      const combined=[...provisional.window,...tail.slice(1)];
      if(!stable(combined)||!tail.every(x=>x.totalIob<=p.maxEndIob&&x.cgm<=b.cgm-p.minDrop)){
        provisional=null; confirmed=null;
      } else if(tail.length>=p.confirmCount&&r.t-after[provisional.index].t>=p.confirmSpan){
        if(!confirmed)confirmed={r,w:combined};
      }
    }
    prior=r;
  }
  if(confirmed)return result("QA_ANCHORS","SYNTHETIC_DIAGNOSTIC_ONLY",{baselineId:b.id,baselineTime:b.t,injectionTime:s.t,endpointId:confirmed.r.id,endpointTime:confirmed.r.t,baselineWindow:before.map(x=>x.id),endpointWindow:confirmed.w.map(x=>x.id)});
  return reject(declineSeen?"END_NOT_ESTABLISHED":"NO_OBSERVED_DECLINE");
}

function runTests(select){
const p={scope:"SYNTHETIC_QA_ONLY",cobMaxPercent:10,baselineCount:3,endpointCount:3,maxGap:10,maxAnchorLag:5,maxSpread:2,maxDrift:2,minDrop:10,maxPreviousIob:1,maxEndIob:1,maxCobMilliG:5,qaLowFloor:60,confirmSpan:10,confirmCount:3};
const mk=()=>({scope:p.scope,profile:"qa-q16-fixture",provenance:"SYNTHETIC_FIXTURE",stamp:"qa-test",coverage:"QA_FIXTURE_COMPLETE",interference:"QA_FIXTURE_NONE",injection:{stamp:"qa-test",confirmed:true,purpose:"CORRECTION",insulin:"RINFAST",t:15},points:[0,5,10,20,25,30,35,40,45,50,55,60].map((t,i)=>({t,id:"qa-p"+i,stamp:"qa-test",quality:"QA_VALID",cgm:[100,101,100,98,85,75,74,75,74,75,74,74][i],previousIob:0,totalIob:i<3?0:i<6?9:0,cobMilliG:0,cobPercent:0}))});
const cases=[
["confirmed plateau",e=>e,"QA_ANCHORS",55],
["low before",e=>{e.points[0].cgm=59;return e},"UNKNOWN"],
["low during decline",e=>{e.points[4].cgm=59;return e},"LOW_CGM_IN_INTERVAL"],
["low after plateau",e=>{e.points[11].cgm=59;return e},"LOW_CGM_IN_INTERVAL"],
["at QA boundary",e=>{e.points[4].cgm=60;return e},"QA_ANCHORS",55],
["not enough confirmation",e=>{e.points=e.points.slice(0,10);return e},"END_NOT_ESTABLISHED"],
["rebound invalidates",e=>{e.points[11].cgm=85;return e},"END_NOT_ESTABLISHED"],
["second decline",e=>{e.points[9].cgm=70;e.points[10].cgm=70;e.points[11].cgm=70;for(let t=65;t<=75;t+=5)e.points.push({...e.points[11],t,id:"qa-extra"+t});return e},"QA_ANCHORS",70],
["post confirmation gap",e=>{e.points[11].t=80;return e},"POST_GAP"],
["remaining insulin",e=>{e.points[11].totalIob=9;return e},"END_NOT_ESTABLISHED"],
["unknown history",e=>{e.coverage="NOT_PROVEN";return e},"COVERAGE_OR_CONTEXT_UNKNOWN"],
["real source denied",e=>{e.provenance="REAL";return e},"QA_SOURCE_REQUIRED"],
["duplicate id",e=>{e.points[11].id=e.points[10].id;return e},"INVALID_EVIDENCE"],
["previous insulin",e=>{e.points[1].previousIob=2;e.points[1].totalIob=2;return e},"BASELINE_RESIDUAL"],
["residual food",e=>{e.points[1].cobPercent=11;return e},"BASELINE_RESIDUAL"],
["late interfering food",e=>{e.points[11].cobPercent=11;return e},"POST_RESIDUAL"],
["not correction",e=>{e.injection.purpose="MEAL";return e},"INVALID_FIXTURE"]
];return cases.map(([name,mut,expected,end])=>{const e=mut(mk()),s=JSON.stringify(e),r=select(e,p);return {name,pass:(r.reason===expected||r.status===expected)&&(end===undefined||r.anchors?.endpointTime===end)&&r.allowWrite===false&&r.allowDose===false&&r.proposal===null&&JSON.stringify(e)===s,actual:r.reason,end:r.anchors?.endpointTime??null}}).concat([{name:"explicit low policy",pass:select(mk(),{...p,qaLowFloor:undefined}).reason==="EXPLICIT_QA_POLICY_REQUIRED"}]);}

module.exports={selectCorrectionFixtureV023,runTests};
if(require.main===module){const results=runTests(selectCorrectionFixtureV023);console.log(JSON.stringify(results,null,2));if(results.some(x=>!x.pass))process.exitCode=1;}
