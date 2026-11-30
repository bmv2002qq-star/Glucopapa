'use strict';
// Disposable synthetic QA only. No patient data, clinical eligibility, dosing or writes.
// Times and thresholds are arbitrary fixture units; no production defaults.
function selectCorrectionFixture(e,p) {
  const scope="SYNTHETIC_QA_ONLY";
  const result=(status,reason,anchors=null)=>({scope,status,reason,anchors,eligibleForClinicalUse:false,allowDose:false,allowWrite:false,autoApply:false,proposal:null});
  const reject=r=>result("UNKNOWN",r);
  const num=x=>Number.isSafeInteger(x)&&x>=0;
  const pos=x=>num(x)&&x>0;
  if(!e||e.scope!==scope||e.profile!=="qa-q16-fixture"||e.provenance!=="SYNTHETIC_FIXTURE")return reject("QA_SOURCE_REQUIRED");
  if(!p||p.scope!==scope||p.cobMaxPercent!==10||!["baselineCount","endpointCount","maxGap","maxAnchorLag","maxSpread","maxDrift","minDrop","maxPreviousIob","maxEndIob","maxCobMilliG"].every(k=>num(p[k]))||p.baselineCount<2||p.endpointCount<2||!pos(p.maxGap)||!pos(p.maxAnchorLag)||!pos(p.minDrop))return reject("EXPLICIT_QA_POLICY_REQUIRED");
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
  const b=before.at(-1);
  let declineSeen=false, prior=b;
  for(let i=0;i<after.length;i++){
    const r=after[i];
    if(r.t-prior.t>p.maxGap)return reject("POST_GAP");
    if(!cleanFood(r)||r.previousIob>p.maxPreviousIob)return reject("POST_RESIDUAL");
    if(r.cgm<=b.cgm-p.minDrop)declineSeen=true;
    if(declineSeen&&i+1>=p.endpointCount){
      const w=after.slice(i+1-p.endpointCount,i+1);
      if(w.every(x=>x.cgm<=b.cgm-p.minDrop&&x.totalIob<=p.maxEndIob)&&stable(w)){
        return result("QA_ANCHORS","SYNTHETIC_DIAGNOSTIC_ONLY",{baselineId:b.id,baselineTime:b.t,injectionTime:s.t,endpointId:r.id,endpointTime:r.t,baselineWindow:before.map(x=>x.id),endpointWindow:w.map(x=>x.id)});
      }
    }
    prior=r;
  }
  return reject(declineSeen?"END_NOT_ESTABLISHED":"NO_OBSERVED_DECLINE");
}
function fixtureTests(select) {
  const p={scope:"SYNTHETIC_QA_ONLY",cobMaxPercent:10,baselineCount:3,endpointCount:3,maxGap:10,maxAnchorLag:5,maxSpread:2,maxDrift:2,minDrop:10,maxPreviousIob:1,maxEndIob:1,maxCobMilliG:5};
  const mk=()=>({scope:p.scope,profile:"qa-q16-fixture",provenance:"SYNTHETIC_FIXTURE",stamp:"qa-test",coverage:"QA_FIXTURE_COMPLETE",interference:"QA_FIXTURE_NONE",injection:{stamp:"qa-test",confirmed:true,purpose:"CORRECTION",insulin:"RINFAST",t:15},points:[0,5,10,20,25,30,35,40,45].map((t,i)=>({t,id:"qa-p"+i,stamp:"qa-test",quality:"QA_VALID",cgm:[100,101,100,98,85,75,74,75,74][i],previousIob:0,totalIob:i<3?0:i<6?9:0,cobMilliG:0,cobPercent:0}))});
  const tests=[
    ["dynamic endpoint",e=>e,"QA_ANCHORS",45],
    ["near-flat baseline",e=>{e.points[0].cgm=99;return e},"QA_ANCHORS",45],
    ["late endpoint",e=>{e.points[6].totalIob=8;e.points.push({...e.points[8],t:50,id:"qa-p9"});return e},"QA_ANCHORS",50],
    ["early endpoint",e=>{e.points[5].totalIob=0;return e},"QA_ANCHORS",40],
    ["non QA source",e=>{e.provenance="REAL";return e},"QA_SOURCE_REQUIRED"],
    ["unknown coverage",e=>{e.coverage="NOT_PROVEN";return e},"COVERAGE_OR_CONTEXT_UNKNOWN"],
    ["food or activity interference",e=>{e.interference="UNKNOWN";return e},"COVERAGE_OR_CONTEXT_UNKNOWN"],
    ["unconfirmed injection",e=>{e.injection.confirmed=false;return e},"INVALID_FIXTURE"],
    ["wrong snapshot",e=>{e.points[1].stamp="qa-other";return e},"INVALID_EVIDENCE"],
    ["duplicate point",e=>{e.points[1].id=e.points[0].id;return e},"INVALID_EVIDENCE"],
    ["unstable baseline",e=>{e.points[0].cgm=90;return e},"BASELINE_NOT_STABLE"],
    ["old insulin",e=>{e.points[1].previousIob=2;e.points[1].totalIob=2;return e},"BASELINE_RESIDUAL"],
    ["COB percent",e=>{e.points[1].cobPercent=11;return e},"BASELINE_RESIDUAL"],
    ["COB absolute",e=>{e.points[1].cobMilliG=6;return e},"BASELINE_RESIDUAL"],
    ["gap",e=>{e.points.splice(4,2);return e},"POST_GAP"],
    ["no drop",e=>{e.points.slice(3).forEach(x=>x.cgm=99);return e},"NO_OBSERVED_DECLINE"],
    ["persistent insulin",e=>{e.points.slice(6).forEach(x=>x.totalIob=8);return e},"END_NOT_ESTABLISHED"],
    ["post food",e=>{e.points[4].cobPercent=12;return e},"POST_RESIDUAL"],
    ["missing CGM",e=>{e.points[4].cgm=null;return e},"INVALID_EVIDENCE"],
    ["not a correction",e=>{e.injection.purpose="MEAL";return e},"INVALID_FIXTURE"],
    ["unstable ending",e=>{e.points[7].cgm=65;return e},"END_NOT_ESTABLISHED"]
  ];
  const outputs=tests.map(([name,mut,expected,end])=>{const e=mut(mk());const input=JSON.stringify(e);const r=select(e,p);const pass=(r.status===expected||r.reason===expected)&&(end===undefined||r.anchors?.endpointTime===end)&&r.allowDose===false&&r.allowWrite===false&&r.autoApply===false&&r.proposal===null&&JSON.stringify(e)===input;return {name,pass,actual:r.status,reason:r.reason,end:r.anchors?.endpointTime??null}});
  const noPolicy=select(mk(),null);outputs.push({name:"no implicit policy",pass:noPolicy.reason==="EXPLICIT_QA_POLICY_REQUIRED"});
  return outputs;
}
module.exports={selectCorrectionFixture,fixtureTests};
if(require.main===module){const results=fixtureTests(selectCorrectionFixture);console.log(JSON.stringify(results,null,2));if(results.some(r=>!r.pass))process.exitCode=1;}
