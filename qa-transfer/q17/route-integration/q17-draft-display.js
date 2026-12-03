/* Q17 UI projection candidate. No persistence, calculation, medical inference or writer API. */
(function(root){
function createQ17DraftDisplay(){
  "use strict";
  const record=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
  const own=(x,k)=>Object.prototype.hasOwnProperty.call(x,k);
  const text=x=>typeof x==="string"&&x.trim().length>0;
  const number=(x,max)=>typeof x==="number"&&Number.isFinite(x)&&x>=0&&x<=max;
  const id=x=>typeof x==="string"&&/^[A-Za-z0-9:_.-]{3,128}$/.test(x);
  function index(items,custom){
    if(!Array.isArray(items))throw Error("Q17_CATALOG_INVALID");
    const result=new Map();
    for(const f of items){
      if(!record(f)||!id(f.id)||!text(f.name)||result.has(f.id)||
          (custom!==f.id.startsWith("user:"))||
          !((f.unit==="г"&&f.basis==="per_100g")||(f.unit==="мл"&&f.basis==="per_100ml")))
        throw Error("Q17_CATALOG_INVALID");
      result.set(f.id,{name:f.name,unit:f.unit,basis:f.basis,
        nutritionStatus:custom?"user_estimate":(text(f.nutritionStatus)?f.nutritionStatus:"unknown")});
    }
    return result;
  }
  function project(handoff,baseCatalog){
    if(!record(handoff)||handoff.schema!=="GFStorage.Q17DraftHandoff.v1"||
        handoff.source!=="GFStorage_NATIVE"||handoff.trustStatus!=="USER_DRAFT_UNVERIFIED"||
        !Number.isSafeInteger(handoff.revision)||handoff.revision<0||
        typeof handoff.restoreEpoch!=="string"||!/^(0|[1-9]\d*)$/.test(handoff.restoreEpoch)||
        typeof handoff.profileToken!=="string"||!/^[a-f0-9]{64}$/.test(handoff.profileToken)||
        !Array.isArray(handoff.plate)||handoff.plate.length>100||
        !Array.isArray(handoff.referencedCustomFoods)||handoff.referencedCustomFoods.length>250)
      throw Error("Q17_HANDOFF_INVALID");
    const base=index(baseCatalog,false),custom=index(handoff.referencedCustomFoods,true);
    const rows=handoff.plate.map((p,position)=>{
      if(!record(p))throw Error("Q17_PLATE_INVALID");
      if(p.kind==="manual"){
        if(!text(p.name)||p.name.trim().length>160||
            ["carbs","protein","fat","kcal"].some(k=>!own(p,k)||!number(p[k],25000))||
            own(p,"amount")||own(p,"unit")||own(p,"foodId"))
          throw Error("Q17_MANUAL_INVALID");
        return {position,kind:"manual",name:p.name,foodId:null,amount:null,unit:null,basis:null,
          declaredTotals:{carbs:p.carbs,protein:p.protein,fat:p.fat,kcal:p.kcal},
          nutritionStatus:"user_estimate",resolution:"MANUAL_TOTALS_ONLY"};
      }
      if(p.kind!=="catalog"||!id(p.foodId)||!number(p.amount,5000)||p.amount===0||
          (own(p,"locked")&&typeof p.locked!=="boolean"))throw Error("Q17_PLATE_INVALID");
      const f=(p.foodId.startsWith("user:")?custom:base).get(p.foodId);
      return {position,kind:"catalog",foodId:p.foodId,amount:p.amount,locked:p.locked??false,
        name:f?.name??null,unit:f?.unit??null,basis:f?.basis??null,
        nutritionStatus:f?.nutritionStatus??"unknown",declaredTotals:null,
        resolution:f?"CATALOG_REFERENCE":"UNRESOLVED_REFERENCE"};
    });
    return {schema:"GFStorage.Q17DraftDisplay.v1",source:handoff.source,trustStatus:handoff.trustStatus,
      revision:handoff.revision,restoreEpoch:handoff.restoreEpoch,profileToken:handoff.profileToken,
      rows,unresolvedCount:rows.filter(r=>r.resolution==="UNRESOLVED_REFERENCE").length,
      allowNumericAnalysis:false,allowWrite:false};
  }
  // Native envelope boundary: never promote an unverified draft or accept extra catalog records.
  function projectInput(input){
    if(!record(input)||input.schema!=="GFStorage.Q17DraftDisplayInput.v1"||
        input.allowNumericAnalysis!==false||input.allowWrite!==false||
        !record(input.draft)||!Array.isArray(input.draft.plate)||
        !Array.isArray(input.baseCatalog)||input.baseCatalog.length>100)
      throw Error("Q17_DISPLAY_INPUT_INVALID");
    const referenced=new Set(input.draft.plate.filter(p=>record(p)&&p.kind==="catalog"&&
      typeof p.foodId==="string"&&!p.foodId.startsWith("user:")).map(p=>p.foodId));
    if(input.baseCatalog.some(f=>!record(f)||!referenced.has(f.id)))
      throw Error("Q17_DISPLAY_INPUT_UNREFERENCED");
    return project(input.draft,input.baseCatalog);
  }
  return Object.freeze({project,projectInput});
}
const api=createQ17DraftDisplay();
if(typeof module==='object'&&module.exports)module.exports=api;else root.GFQ17DraftDisplay=api;
})(globalThis);
