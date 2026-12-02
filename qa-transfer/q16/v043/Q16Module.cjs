'use strict';
// Q16 facade for the existing scoped GFStorage completion envelope.
// Native owner port must obtain this envelope; this JS file does not grant access.
// Normalized evidence must be constructed by the native adapter, not by UI.
const arithmetic=require('./Q16Arithmetic.cjs');
const observations=require('./Q16Observations.cjs');
const VERSION='0.1.1';
const DOMAINS=Object.freeze(['cgm','events','mealSessions','mealHistory','conditionPeriods','settingHistory']);
const count=n=>Number.isSafeInteger(n)&&n>=0;
const id=s=>typeof s==='string'&&s.trim().length>0;
const exactDomains=keys=>Array.isArray(keys)&&keys.length===DOMAINS.length&&new Set(keys).size===DOMAINS.length&&DOMAINS.every(k=>keys.includes(k));
// Native caller requests a millisecond-aligned UTC end; reject unsupported precision
// rather than rounding an evidence boundary. A shorter analysis period may be inside the scan.
function utcMs(s){
  if(typeof s!=='string'||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,3})?Z$/.test(s))return null;
  const ms=Date.parse(s);
  if(!Number.isFinite(ms))return null;
  const canonical=new Date(ms).toISOString();
  const normalized=s.replace(/(?:\.(\d{1,3}))?Z$/,(_,v)=>'.'+(v||'').padEnd(3,'0')+'Z');
  return canonical===normalized?ms:null;
}
function refusal(reason){return {technicalStatus:'NOT_VERIFIED',reason,initial:null,history:null,autoApply:false,allowDose:false};}
function readCompletion(f){
  if(!f||f.scanComplete!==true||!id(f.sessionId)||!id(f.profileId)||!id(f.timeZone)||
      !count(f.revision)||!count(f.inputRevision)||f.inputRevision>f.revision||
      !count(f.restoreEpoch)||!count(f.q16PermissionGeneration)||!exactDomains(f.domains))return refusal('INCOMPLETE_SCOPED_SCAN');
  if(f.schema!=='GFStorage.YearSession.v1'||f.moduleId!=='GFCoefficients'||f.chronologicalOrder!==true)
    return refusal('UNEXPECTED_NATIVE_SESSION');
  const from=utcMs(f.fromUtc),through=utcMs(f.throughUtc);
  if(from===null||through===null||from>=through)return refusal('INVALID_NATIVE_PERIOD');
  if(!f.domainCounts||!exactDomains(Object.keys(f.domainCounts)))return refusal('NATIVE_COUNTS_MISSING');
  const c=f.q16ScopedCoverage;
  if(!c||c.status!=='SCOPED_RECORDED_ROWS_VERIFIED'||c.scope!=='RECORDED_SQLITE_SNAPSHOT_ONLY'||
     !c.domains||!exactDomains(Object.keys(c.domains)))return refusal('RECORDED_ROWS_NOT_VERIFIED');
  for(const k of DOMAINS){
    const d=c.domains[k],n=f.domainCounts[k];
    if(!d||!['recorded','eligible','placed','unplaced','excludedByWindow'].every(n=>count(d[n]))||
       d.eligible>d.recorded||d.placed>d.eligible||d.unplaced!==d.eligible-d.placed||
       d.excludedByWindow!==d.recorded-d.eligible)return refusal('RECORDED_ROW_COUNTS_MISMATCH');
    if(!n||!count(n.pages)||n.pages<1||n.scanned!==d.eligible||n.rows!==d.placed||
       n.unplaced!==d.unplaced||n.sourceScanned!==d.recorded)return refusal('NATIVE_COUNTS_MISMATCH');
  }
  if(f.coverage!=='NOT_PROVEN'||c.coverage!=='NOT_PROVEN'||
     f.allowDose!==false||f.allowWrite!==false||f.autoApply!==false||
     c.allowDose!==false||c.allowWrite!==false||c.permitsCalculation!==false)return refusal('UNEXPECTED_PORT_CONTRACT');
  return {technicalStatus:'RECORDED_ROWS_VERIFIED',coverage:'NOT_PROVEN',context:{
    profileId:f.profileId,revision:f.revision,inputRevision:f.inputRevision,epoch:f.restoreEpoch,
    permissionGeneration:f.q16PermissionGeneration,timeZone:f.timeZone,sessionId:f.sessionId
  },sourcePeriod:{fromUtc:f.fromUtc,throughUtc:f.throughUtc},autoApply:false,allowDose:false};
}
function evaluate(f,snapshot){
  const r=readCompletion(f);
  if(r.technicalStatus!=='RECORDED_ROWS_VERIFIED')return r;
  if(!snapshot||Object.keys(r.context).some(k=>snapshot[k]!==r.context[k]))return refusal('SNAPSHOT_CONTEXT_MISMATCH');
  const from=utcMs(snapshot.fromIso),asOf=utcMs(snapshot.asOfIso);
  if(from===null||asOf===null||from>=asOf||from<utcMs(r.sourcePeriod.fromUtc)||asOf!==utcMs(r.sourcePeriod.throughUtc))
    return refusal('SNAPSHOT_PERIOD_MISMATCH');
  // Native finish verifies only recorded rows; it cannot authorize an initial estimate.
  // Historical observations can still be shown as test/descriptive output.
  const history=observations.analyze(snapshot);
  if(history.status!=='OBSERVATIONS_ONLY')return refusal(history.reason);
  return {...r,version:VERSION,initial:null,initialReason:'DAILY_COVERAGE_NOT_PROVEN_BY_PORT',
    history,estimate:null,estimateReason:'HISTORICAL_POLICY_PENDING',outputScope:'TECHNICAL_OBSERVATIONS_ONLY'};
}
// Pure entrypoint for separately supplied, independently verified completed-day totals.
// Never called from readCompletion/evaluate merely because traversal succeeded.
function evaluateInitial(input){return arithmetic.initial(input);}
module.exports=Object.freeze({VERSION,DOMAINS,readCompletion,evaluate,evaluateInitial});
