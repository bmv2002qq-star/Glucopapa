'use strict';
// Q16 arithmetic kernel candidate. No storage, no clock, no setting changes.
// Callers must independently establish eligibility, coverage and provenance.
// Returned values are arithmetic observations, not treatment recommendations.
(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.Q16Arithmetic=api;
})(typeof globalThis!=='undefined'?globalThis:this,function(){
  const VERSION='0.1.0';
  const nonnegative=x=>typeof x==='number'&&Number.isFinite(x)&&x>=0;
  const positive=x=>nonnegative(x)&&x>0;
  const id=x=>typeof x==='string'&&x.trim().length>0;
  const unknown=reason=>Object.freeze({status:'UNKNOWN',reason,value:null});
  function number(value,unit,method){
    return Number.isFinite(value)?Object.freeze({status:'ARITHMETIC_ONLY',value,unit,method,version:VERSION}):unknown('NONFINITE_RESULT');
  }
  // Totals belong to one completed profile day, with both logs independently verified.
  function initial(input){
    if(!input||input.completeRinFast!==true||input.completeLevemir!==true||input.completedDay!==true)
      return unknown('DAILY_COVERAGE_UNPROVEN');
    const {rinfast,levemir}=input;
    if(!nonnegative(rinfast)||!nonnegative(levemir))return unknown('INVALID_DAILY_TOTAL');
    const total=rinfast+levemir;
    if(!positive(total))return unknown('INVALID_DAILY_TOTAL');
    const uk=number(500/total,'g/U','500'),isf=number(100/total,'mmol/L/U','1800');
    if(uk.status!=='ARITHMETIC_ONLY'||isf.status!=='ARITHMETIC_ONLY'||!positive(uk.value)||!positive(isf.value))
      return unknown('INVALID_ARITHMETIC_RESULT');
    return Object.freeze({status:'ARITHMETIC_ONLY',total,uk,isf,version:VERSION});
  }
  // Pair data are explicitly linked facts, not nearest-time guesses.
  function mealObservation(pair){
    if(!pair||pair.confirmed!==true||pair.linkProven!==true||pair.mealPurposeProven!==true||pair.rescue!==false||
       !id(pair.mealId)||!id(pair.injectionId))return unknown('MEAL_PAIR_UNPROVEN');
    if(!nonnegative(pair.carbs)||!positive(pair.mealInsulin))return unknown('INVALID_MEAL_PAIR');
    // mealInsulin must be the verified meal-only component (never infer a split).
    return number(pair.carbs/pair.mealInsulin,'g/U','GF_MEAL_OBSERVATION');
  }
  // Descriptive ratio of sums for a supplied set of explicitly linked pairs.
  // Coverage of a whole day is an upstream requirement, not inferred from rows.
  function diary(pairs){
    if(!Array.isArray(pairs)||pairs.length===0)return unknown('EMPTY_PAIRS');
    const meals=new Set(),injections=new Set();
    let c=0,u=0;
    for(const p of pairs){
      const r=mealObservation(p);
      if(r.status!=='ARITHMETIC_ONLY')return unknown(r.reason);
      if(meals.has(p.mealId)||injections.has(p.injectionId))return unknown('DUPLICATE_PAIR_EVIDENCE');
      meals.add(p.mealId);injections.add(p.injectionId);
      c+=p.carbs;u+=p.mealInsulin;
    }
    if(!nonnegative(c)||!positive(u))return unknown('INVALID_SUMS');
    const r=number(c/u,'g/U','DIARY_DESCRIPTIVE');
    return r.status==='ARITHMETIC_ONLY'?Object.freeze({...r,carbs:c,mealInsulin:u,pairs:pairs.length}):r;
  }
  // Endpoints are supplied by a separate evidence-selection layer.
  // Signed observations remain signed; no claim of causal isolation or eligibility.
  function correctionObservation(input){
    if(!input||input.confirmed!==true||input.correctionPurposeProven!==true||input.endpointsProven!==true||
       !id(input.injectionId)||!id(input.beforeId)||!id(input.afterId)||input.beforeId===input.afterId)
      return unknown('CORRECTION_EVIDENCE_UNPROVEN');
    if(!positive(input.before)||!positive(input.after)||!positive(input.correctionInsulin))return unknown('INVALID_CORRECTION_INPUT');
    return number((input.before-input.after)/input.correctionInsulin,'mmol/L/U','GF_CORRECTION_OBSERVATION');
  }
  return Object.freeze({VERSION,initial,mealObservation,diary,correctionObservation});
});
