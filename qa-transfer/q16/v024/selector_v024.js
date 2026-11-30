'use strict';
// Disposable synthetic QA only. No patient data, clinical eligibility, dosing or writes.
// Times and thresholds are arbitrary fixture units; no production defaults.
function selectCorrectionFixtureV024(e,p) {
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
  const allBefore=rows.filter(r=>r.t<s.t);
  const before=allBefore.slice(-p.baselineCount);
  const after=rows.filter(r=>r.t>s.t);
  const cleanFood=r=>r.cobPercent<=p.cobMaxPercent&&r.cobMilliG<=p.maxCobMilliG;
  const stable=a=>Math.max(...a.map(r=>r.cgm))-Math.min(...a.map(r=>r.cgm))<=p.maxSpread&&Math.abs(a.at(-1).cgm-a[0].cgm)<=p.maxDrift;
  const contiguous=a=>a.every((r,i)=>!i||r.t-a[i-1].t<=p.maxGap);
  if(before.length!==p.baselineCount||s.t-before.at(-1).t>p.maxAnchorLag||!contiguous(before))return reject("BASELINE_COVERAGE");
  if(!stable(before))return reject("BASELINE_NOT_STABLE");
  if(!before.every(r=>cleanFood(r)&&r.previousIob<=p.maxPreviousIob&&r.totalIob<=p.maxPreviousIob))return reject("BASELINE_RESIDUAL");
  if(!after.length||after[0].t-s.t>p.maxAnchorLag)return reject("POST_COVERAGE");
  // The measurement at the injection instant is neither a before nor an after anchor,
  // but it is evidence and must never escape the safety/continuity gates.
  const atShot=rows.filter(r=>r.t===s.t);
  const interval=[...allBefore,...atShot,...after];
  if(interval.some(r=>r.cgm<p.qaLowFloor))return reject("LOW_CGM_IN_INTERVAL");
  if(!contiguous(interval))return reject("POST_GAP");
  if(!allBefore.every(r=>cleanFood(r)&&r.previousIob<=p.maxPreviousIob&&r.totalIob<=p.maxPreviousIob))return reject("BASELINE_RESIDUAL");
  if([...atShot,...after].some(r=>!cleanFood(r)||r.previousIob>p.maxPreviousIob))return reject("POST_RESIDUAL");
  const b=before.at(-1);
  const admissible=r=>r.cgm<=b.cgm-p.minDrop&&r.totalIob<=p.maxEndIob;
  const declineSeen=after.some(r=>r.cgm<=b.cgm-p.minDrop);
  // Test each local plateau independently. Its confirmation window is finite;
  // subsequent observations are checked for renewed material movement or insulin,
  // not for indefinite exact flatness across overlapping windows.
  // Same QA policy as v023; no threshold fitting to observed cases.
  for(let i=p.endpointCount-1;i<after.length;i++){
    const w=after.slice(i+1-p.endpointCount,i+1);
    if(!w.every(admissible)||!stable(w))continue;
    let j=i+p.confirmCount-1;
    while(j<after.length&&after[j].t-after[i].t<p.confirmSpan)j++;
    if(j>=after.length)continue;
    const confirmedWindow=after.slice(i+1-p.endpointCount,j+1);
    if(!confirmedWindow.every(admissible)||!stable(confirmedWindow))continue;
    const r=after[j];
    if(after.slice(j+1).some(x=>!admissible(x)||Math.abs(x.cgm-r.cgm)>p.maxSpread))continue;
    return result("QA_ANCHORS","SYNTHETIC_DIAGNOSTIC_ONLY",{baselineId:b.id,baselineTime:b.t,injectionTime:s.t,endpointId:r.id,endpointTime:r.t,baselineWindow:before.map(x=>x.id),endpointWindow:confirmedWindow.map(x=>x.id)});
  }
  return reject(declineSeen?"END_NOT_ESTABLISHED":"NO_OBSERVED_DECLINE");
}
module.exports=selectCorrectionFixtureV024;
