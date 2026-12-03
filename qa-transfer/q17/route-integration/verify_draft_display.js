'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const crypto=require('node:crypto');
const {project,projectInput}=require('./q17-draft-display.js');
const source=fs.readFileSync(process.argv[2]);
const html=source.toString('utf8');
const marker='<script id="foodsData" type="application/json">';
assert.equal(html.split(marker).length,2);
const base=JSON.parse(html.split(marker)[1].split('</script>')[0]);
const handoff={schema:'GFStorage.Q17DraftHandoff.v1',source:'GFStorage_NATIVE',trustStatus:'USER_DRAFT_UNVERIFIED',revision:5,restoreEpoch:'0',profileToken:'a'.repeat(64),referencedCustomFoods:[]};
let count=0,grams=0,ml=0;
for(let i=0;i<base.length;i+=100){
  const group=base.slice(i,i+100);
  const p={...handoff,plate:group.map(f=>({kind:'catalog',foodId:f.id,amount:123,locked:true}))};
  const result=project(p,base);
  assert.equal(result.unresolvedCount,0);
  assert.equal(result.allowWrite,false);
  assert.equal(result.allowNumericAnalysis,false);
  assert.equal(result.rows.length,group.length);
  result.rows.forEach((r,j)=>{
    const f=group[j];
    assert.deepEqual([r.position,r.foodId,r.name,r.amount,r.unit,r.basis,r.nutritionStatus,r.locked,r.declaredTotals,r.resolution],
      [j,f.id,f.name,123,f.unit,f.basis,f.nutritionStatus,true,null,'CATALOG_REFERENCE']);
    count++;if(r.unit==='г')grams++;else if(r.unit==='мл')ml++;else throw Error('unit');
  });
}
assert.equal(count,base.length);assert.equal(count,grams+ml);
console.log(JSON.stringify({status:'PASS',sourceSha256:crypto.createHash('sha256').update(source).digest('hex'),catalogRows:count,grams,ml,scope:'JS display projection; not Android or medical validation'},null,2));

/* Native envelope boundary: synthetic structural checks, not treatment validation. */
const liquid=base.find(f=>f.unit==='мл');
assert.ok(liquid);
const draft={...handoff,plate:[
  {kind:'catalog',foodId:liquid.id,amount:120},
  {kind:'manual',name:'Manual',carbs:0,protein:3,fat:4,kcal:48},
  {kind:'catalog',foodId:'___',amount:25}]};
assert.ok(!base.some(f=>f.id==='___'));
const input={schema:'GFStorage.Q17DraftDisplayInput.v1',draft,baseCatalog:[liquid],allowNumericAnalysis:false,allowWrite:false};
const projected=projectInput(input);
assert.equal(projected.rows[0].unit,'мл');
assert.equal(projected.rows[1].amount,null);
assert.ok(projected.rows[2].unit===null&&projected.unresolvedCount===1);
assert.ok(!projected.allowWrite&&!projected.allowNumericAnalysis);
assert.equal(projectInput({...input,draft:{...draft,plate:[]},baseCatalog:[]}).rows.length,0);
assert.throws(()=>projectInput({...input,allowWrite:true}),/Q17_DISPLAY_INPUT_INVALID/);
assert.throws(()=>projectInput({...input,allowNumericAnalysis:true}),/Q17_DISPLAY_INPUT_INVALID/);
assert.throws(()=>projectInput({...input,allowWrite:undefined}),/Q17_DISPLAY_INPUT_INVALID/);
assert.throws(()=>projectInput({...input,schema:'wrong'}),/Q17_DISPLAY_INPUT_INVALID/);
assert.throws(()=>projectInput({...input,baseCatalog:[liquid,base.find(f=>f.id!==liquid.id)]}),/Q17_DISPLAY_INPUT_UNREFERENCED/);
assert.throws(()=>projectInput({...input,baseCatalog:[liquid,liquid]}),/Q17_CATALOG_INVALID/);
assert.throws(()=>projectInput({...input,draft:{...draft,trustStatus:'CONFIRMED'}}),/Q17_HANDOFF_INVALID/);
console.log(JSON.stringify({status:'PASS',nativeEnvelopeAssertions:12,scope:'read-only JS boundary'}));
