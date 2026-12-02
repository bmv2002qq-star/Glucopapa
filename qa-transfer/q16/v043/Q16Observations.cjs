'use strict';
// Q16 autonomous observation layer. Internal candidate input contract, not GFStorage wire format.
// Accepts one scoped snapshot and emits observations only; no treatment setting writes.
const arithmetic=require('./Q16Arithmetic.cjs');
const VERSION='0.1.2';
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
      snapshot.inputRevision>snapshot.revision||!revision(snapshot.epoch)||!revision(snapshot.permissionGeneration)||!ident(snapshot.timeZone))return fail('INVALID_CONTEXT');
  const from=iso(snapshot.fromIso),end=iso(snapshot.asOfIso);
  if(from===null||end===null||from>=end)return fail('INVALID_TIME_SCOPE');
  let formatter;
  try{formatter=new Intl.DateTimeFormat('en-GB',{timeZone:snapshot.timeZone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});}
  catch(_){return fail('INVALID_TIME_ZONE');}
  if(!Array.isArray(snapshot.meals)||!Array.isArray(snapshot.corrections))return fail('MISSING_OBSERVATION_INPUT');
  const inScope=ms=>ms!==null&&ms>=from&&ms<=end;
  const local=ms=>{
    const p=Object.fromEntries(formatter.formatToParts(new Date(ms)).map(x=>[x.type,x.value]));
    const date=p.year+'-'+p.month+'-'+p.day;
    const day=new Date(Date.UTC(Number(p.year),Number(p.month)-1,Number(p.day)));
    if(Number(p.hour)<3)day.setUTCDate(day.getUTCDate()-1);
    return {date,window:SLOTS[Math.floor(Number(p.hour)/6)],day:day.toISOString().slice(0,10)};
  };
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
       r.inputRevision!==snapshot.inputRevision||r.epoch!==snapshot.epoch||r.permissionGeneration!==snapshot.permissionGeneration){reject('CONTEXT_MISMATCH');continue;}
    if(injections.get(r.injectionId)>1||(kind==='UK'&&meals.get(r.mealId)>1)){reject('DUPLICATE_EVIDENCE');continue;}
    const available=iso(r.availableAtIso);
    if(available===null||available>end){reject('EVIDENCE_NOT_AVAILABLE_AS_OF');continue;}
    const injection=iso(r.injectionIso);
    if(!inScope(injection)||available<injection){reject('INJECTION_OUTSIDE_SCOPE');continue;}
    let result;const stamp=local(injection),window=stamp.window;
    if(kind==='UK'){
      const meal=iso(r.mealIso);
      if(!inScope(meal)||available<meal){reject('MEAL_OUTSIDE_SCOPE');continue;}
      // Cross-slot policy is still open; do not assign the pair to either window.
      const mealStamp=local(meal);
      if(mealStamp.window!==window||mealStamp.date!==stamp.date||mealStamp.day!==stamp.day){reject('CROSS_WINDOW_POLICY_PENDING');continue;}
      result=arithmetic.mealObservation(r);
    }else{
      const before=iso(r.beforeIso),after=iso(r.afterIso);
      if(!inScope(before)||!inScope(after)||before>injection||after<=injection||available<after){reject('CORRECTION_ENDPOINTS_OUTSIDE_SCOPE');continue;}
      result=arithmetic.correctionObservation(r);
    }
    if(result.status!=='ARITHMETIC_ONLY'){reject(result.reason);continue;}
    obs.push({kind,window,day:stamp.day,injectionId:r.injectionId,at:r.injectionIso,
      evidenceIds:kind==='UK'?[r.mealId,r.injectionId]:[r.injectionId,r.beforeId,r.afterId],
      value:result.value,unit:result.unit,status:'OBSERVATION_ONLY'});
  }
  // Descriptive counts and two previously investigated summaries. Neither is selected as an estimate.
  // Counts describe the input; they do not prove complete history or independent physiological effects.
  const median=values=>{
    if(!values.length)return null;
    const a=values.slice().sort((x,y)=>x-y),mid=Math.floor(a.length/2);
    return a.length%2?a[mid]:a[mid-1]/2+a[mid]/2;
  };
  const summary=SLOTS.flatMap(window=>['UK','ISF'].map(kind=>{
    const group=obs.filter(x=>x.kind===kind&&x.window===window);
    const days=new Map();
    for(const x of group){if(!days.has(x.day))days.set(x.day,[]);days.get(x.day).push(x.value);}
    return {kind,window,unit:kind==='UK'?'g/U':'mmol/L/U',status:'DESCRIPTIVE_ONLY',
      observationCount:group.length,observedDayCount:days.size,
      medianOfObservations:median(group.map(x=>x.value)),
      medianOfDayMedians:median([...days.values()].map(median)),
      estimate:null};
  }));
  return {status:'OBSERVATIONS_ONLY',version:VERSION,summary,
    context:{profileId:snapshot.profileId,revision:snapshot.revision,inputRevision:snapshot.inputRevision,epoch:snapshot.epoch,permissionGeneration:snapshot.permissionGeneration,timeZone:snapshot.timeZone,fromIso:snapshot.fromIso,asOfIso:snapshot.asOfIso},
    observations:obs,excluded,estimate:null,estimateReason:'HISTORICAL_ELIGIBILITY_AND_AGGREGATION_POLICY_PENDING'};
}
module.exports=Object.freeze({VERSION,SLOTS,analyze});
