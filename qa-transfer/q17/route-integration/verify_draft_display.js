'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const crypto=require('node:crypto');
const {project}=require('./q17-draft-display.js');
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
