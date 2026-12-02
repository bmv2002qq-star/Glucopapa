'use strict';
// Q16 autonomous observation layer. Internal candidate input contract, not GFStorage wire format.
// Accepts one scoped snapshot and emits observations only; no treatment setting writes.
const arithmetic=require('./Q16Arithmetic.cjs');
const VERSION='0.1.0';
const SLOTS=Object.freeze(['00-06','06-12','12-18','18-00']);
const iso=x=>{
  if(typeof x!=='string'||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,3})?(?:Z|[+-]\d\d:\d\d)$/.test(x))return null;
  const m=/^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)/.exec(x);
  const [y,mo,d,h,mi,ss]=m.slice(1).map(Number),cal=new Date(Date.UTC(y,mo-1,d));
  const off=/[+-](\d\d):(\d\d)$/.exec(x);
  if(cal.getUTCFullYear()!==y||cal.getUTCMonth()+1!==mo||cal.getUTCDate()!==d||h>23||mi>59||ss>59||
    (off&&(Number(off[1])>14||Number(off[2])>59||(Number(off[1])===14&&Number(off[2])!==0))))return null;
  const ms=Date.parse(x);return Number.isFinite(ms)?ms:null;
};
const ident=x=>typeof x==='string'&&x.trim().length>0;
const revision=x=>Number.isSafeInteger(x)&&x>=0;
const fail=reason=>({status:'UNKNOWN',reason,observations:[]});
function analyze(snapshot){
  if(!snapshot||!ident(snapshot.profileId)||!revision(snapshot.revision)||!revision(snapshot.inputRevision)||
      snapshot.inputRevision>snapshot.revision||!revision(snapshot.epoch)||!ident(snapshot.timeZone))return fail('INVALID_CONTEXT');
  const from=iso(snapshot.fromIso),end=iso(snapshot.asOfIso);
  if(from===null||end===null||from>=end)return fail('INVALID_TIME_SCOPE');
  let formatter;
  try{formatter=new Intl.DateTimeFormat('en-GB',{timeZone:snapshot.timeZone,hour:'2-digit',minute:'2-digit',hourCycle:'h23'});}
  catch(_){return fail('INVALID_TIME_ZONE');}
  if(!Array.isArray(snapshot.meals)||!Array.isArray(snapshot.corrections))return fail('MISSING_OBSERVATION_INPUT');
  const inScope=ms=>ms!==null&&ms>=from&&ms<=end;
  const slot=ms=>{const p=formatter.formatToParts(new Date(ms));return SLOTS[Math.floor(Number(p.find(x=>x.type==='hour').value)/6)];};
  const rows=[...snapshot.meals.map(row=>({row,kind:'UK'})),...snapshot.corrections.map(row=>({row,kind:'ISF'}))];
  const obs=[],excluded=[];
  // All uses of an injection ID and all uses of a meal ID are counted before calculation.
  // Ambiguous duplicated evidence is refused rather than selecting the first record.
  const injections=new Map(),meals=new Map();
  for(const {row,kind} of rows){
    if(!row)continue;
    if(ident(row.injectionId))injections.set(row.injectionId,(injections.get(row.injectionId)||0)+1);
    if(kind==='UK'&&ident(row.mealId))meals.set(row.mealId,(meals.get(row.mealId)||0)+1);
  }
  for(const {row:r,kind} of rows){
    const reject=reason=>excluded.push({kind,injectionId:r?.injectionId??null,reason});
    if(!r||r.profileId!==snapshot.profileId||r.revision!==snapshot.revision||
       r.inputRevision!==snapshot.inputRevision||r.epoch!==snapshot.epoch){reject('CONTEXT_MISMATCH');continue;}
    if(injections.get(r.injectionId)>1||(kind==='UK'&&meals.get(r.mealId)>1)){reject('DUPLICATE_EVIDENCE');continue;}
    const injection=iso(r.injectionIso);
    if(!inScope(injection)){reject('INJECTION_OUTSIDE_SCOPE');continue;}
    let result,window=slot(injection);
    if(kind==='UK'){
      const meal=iso(r.mealIso);
      if(!inScope(meal)){reject('MEAL_OUTSIDE_SCOPE');continue;}
      // Cross-slot policy is still open; do not assign the pair to either window.
      if(slot(meal)!==window){reject('CROSS_WINDOW_POLICY_PENDING');continue;}
      result=arithmetic.mealObservation(r);
    }else{
      const before=iso(r.beforeIso),after=iso(r.afterIso);
      if(!inScope(before)||!inScope(after)||before>injection||after<=injection){reject('CORRECTION_ENDPOINTS_OUTSIDE_SCOPE');continue;}
      result=arithmetic.correctionObservation(r);
    }
    if(result.status!=='ARITHMETIC_ONLY'){reject(result.reason);continue;}
    obs.push({kind,window,injectionId:r.injectionId,at:r.injectionIso,
      evidenceIds:kind==='UK'?[r.mealId,r.injectionId]:[r.injectionId,r.beforeId,r.afterId],
      value:result.value,unit:result.unit,status:'OBSERVATION_ONLY'});
  }
  return {status:'OBSERVATIONS_ONLY',version:VERSION,
    context:{profileId:snapshot.profileId,revision:snapshot.revision,inputRevision:snapshot.inputRevision,epoch:snapshot.epoch,timeZone:snapshot.timeZone,fromIso:snapshot.fromIso,asOfIso:snapshot.asOfIso},
    observations:obs,excluded,estimate:null,estimateReason:'HISTORICAL_ELIGIBILITY_AND_AGGREGATION_POLICY_PENDING'};
}
module.exports=Object.freeze({VERSION,SLOTS,analyze});
