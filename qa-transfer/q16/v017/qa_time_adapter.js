'use strict';
// Test-host adapter only, existing donor used for local slot IDs; day boundary QA validation separately.
const grid=require('./GFTimeGridV3_v0.2.0.js');
function local(iso,zone){grid.validIso(iso);grid.validZone(zone);return Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).formatToParts(new Date(iso)).filter(x=>x.type!=='literal').map(x=>[x.type,x.value]));}
function period(a,b,z){try{let x=local(a,z),y=local(b,z);if(![x,y].every(t=>t.hour==='03'&&t.minute==='00'&&t.second==='00')||!a.endsWith('.000Z')||!b.endsWith('.000Z'))return false;let next=new Date(Date.UTC(+x.year,+x.month-1,+x.day+1));return next.toISOString().slice(0,10)===[y.year,y.month,y.day].join('-')}catch{return false}}
module.exports=Object.freeze({version:grid.VERSION,period,slot:(iso,zone)=>grid.slotForInstant(iso,zone).id});
