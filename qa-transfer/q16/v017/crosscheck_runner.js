'use strict';
// Disposable host runner; synthetic inputs only, no app integration.
const fs=require('node:fs'),core=require('./research_core'),grid=require('./qa_time_adapter');
const cases=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const outputs=cases.map(({id,context,day,correction})=>({id,tdd:core.dayTdd(day,context,grid),daily:core.dailyUk(day,context,grid),slots:core.slotUk(day,context,grid),equation:core.correctionEquation(correction,context)}));
fs.writeFileSync(process.argv[3],JSON.stringify(outputs,null,2));
