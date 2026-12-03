#!/usr/bin/env python3
"""Review-only reader hardening on exact TIME-004 candidate. No production permissions."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_ret017_time_guard_candidate.py")],check=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assets=root/"app/src/main/assets/www"
def change(path,before,after,replacements):
    assert sha(path)==before,(path,sha(path))
    s=path.read_text()
    for a,b in replacements:
        assert s.count(a)==1,(path,a)
        s=s.replace(a,b)
    path.write_text(s)
    assert sha(path)==after,(path,sha(path))
change(assets/"q03/gf_normalized_facts_v3.js",
"dd6716335603448d661bba91aa4ec272016efb5c90f7299b38f3119d69e7d3d3","d7437ae22100237543dbc0e606894d8b84b8658e67a583909f5de0ef5afea06d",[
("if(s?.status!=='completed'||!isObj(plate)","if(s?.status!=='completed'||(Object.prototype.hasOwnProperty.call(s,'userConfirmed')&&s.userConfirmed!==true)||!isObj(plate)")])
change(assets/"m02/gf_journal_readonly_shared.js",
"853fa7580531227bf448b27278b44c6302a570fb67040d795c177b532d097a8b","30b7d3b55f388b750691ed2c1a6349e180d993716cac6ba05169ad3c7b418cb9",[
(" const actual=hasConfirmed&&validPlate(s.actualPlate)?clone(s.actualPlate):null;",""" const confirmationContradicted=Object.prototype.hasOwnProperty.call(s,'userConfirmed')&&s.userConfirmed!==true;
 const actual=hasConfirmed&&!confirmationContradicted&&validPlate(s.actualPlate)?clone(s.actualPlate):null;
 if(hasConfirmed&&confirmationContradicted)warnings.push('MEAL_CONFIRMATION_CONTRADICTED:'+id);"""),
("  const missingMeals=new Set(item.payload.journal.mealSessions.filter(x=>x.incompleteActual).map(x=>x.id));","""  const missingMeals=new Set(item.payload.journal.mealSessions.filter(x=>x.incompleteActual).map(x=>x.id));
  const contradictedMeals=new Set(item.warnings.filter(x=>x.startsWith("MEAL_CONFIRMATION_CONTRADICTED:")).map(x=>x.slice("MEAL_CONFIRMATION_CONTRADICTED:".length)));"""),
("   if(r.kind==='research_forecast'){","""   if(r.kind==='meal'&&contradictedMeals.has(r.id)){r.description='Еда · подтверждение противоречиво';r.detail='Факт приёма не подтверждён: не включён в итог';}
   if(r.kind==='research_forecast'){""")])
assert sha(assets/"m02/gf_journal_core_shared.js")=="5b1c833add289c19ecda9cced275cc0d47de2e7f9a4ef7fe50ae339d5782d9c0"
assert sha(assets/"m02/gf_normalized_facts_shared.js")=="fb6cab42034474bbd7472a7add6b9998c81bbf10d96fdd1dba4022c8498af99e"
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q03AndroidReadOnlyTest.kt"
assert sha(test)=="9cf5c9def399e3cfdd68c74d6a58a2d50ce62f0ee3dae6102f0e7f05bd03f95b"
old=test.read_text()
addition=r'''
    private fun ret017ContradictionFixture(value:Any):Pair<Long,String>{
        val (db,store)=create()
        fixture(db,store.revision()+1)
        val revision=store.revision()
        val original=db.readableDatabase.rawQuery("SELECT payload_json FROM v3_meal_sessions WHERE session_id='session-1'",null)
            .use{c->assertTrue(c.moveToFirst());JSONObject(c.getString(0))}
        original.put("userConfirmed",value)
        // Deliberately contradictory synthetic row; never a production producer.
        db.writableDatabase.execSQL("UPDATE v3_meal_sessions SET payload_json=? WHERE session_id='session-1'",arrayOf(original.toString()))
        val stored=original.toString()
        db.close()
        return revision to stored
    }
    private fun ret017VerifyFixtureUnchanged(revision:Long,expected:String){
        val db=GfDbHelper(ctx())
        try{
            assertEquals(expected,db.readableDatabase.rawQuery("SELECT payload_json FROM v3_meal_sessions WHERE session_id='session-1'",null).use{c->assertTrue(c.moveToFirst());c.getString(0)})
            assertEquals(revision,db.readableDatabase.rawQuery("SELECT revision FROM v3_meta WHERE id=1",null).use{c->assertTrue(c.moveToFirst());c.getLong(0)})
            assertEquals(1L,db.readableDatabase.rawQuery("SELECT COUNT(*) FROM v3_events",null).use{c->c.moveToFirst();c.getLong(0)})
        }finally{db.close()}
    }
    @Test fun ret017Q03ContradictoryMealIsNotCounted(){
        for(value in listOf<Any>(false,"true")){
            val (rev,stored)=ret017ContradictionFixture(value)
            ActivityScenario.launch(MainActivity::class.java).use{scenario->
                load(scenario)
                val state=JSONObject(eval(scenario,"JSON.stringify(GFNormalizedFactsV3.read(GPV3V3Bridge))"))
                assertEquals(rev,state.getLong("revision"))
                val summary=state.getJSONObject("summary")
                assertEquals(0,summary.getInt("confirmedMealCount"))
                assertEquals(0.0,summary.getDouble("totalCarbsGrams"),0.0)
                val rows=state.getJSONArray("rows")
                val meal=(0 until rows.length()).map{rows.getJSONObject(it)}.single{it.getString("kind")=="mealSession"}
                assertTrue(meal.isNull("carbsGrams"))
                assertFalse(meal.getBoolean("counted"))
                val linked=(0 until rows.length()).map{rows.getJSONObject(it)}.single{it.getString("kind")=="legacyMeal"}
                assertEquals("LINKED",linked.getString("status"))
                assertFalse(linked.getBoolean("counted"))
            }
            ret017VerifyFixtureUnchanged(rev,stored)
        }
    }

    @Test fun ret017ActualJournalContradictionHasNoConfirmedLabelOrTotals(){
        val (rev,stored)=ret017ContradictionFixture(false)
        ActivityScenario.launch(MainActivity::class.java).use{scenario->
            var ready=false
            for(i in 0 until 60){
                ready=eval(scenario,"String(document.readyState==='complete' && !!window.GFJournalReadOnlyV3 && !!window.GPV3V3Host)")=="true"
                if(ready)break
                Thread.sleep(150)
            }
            assertTrue("Actual main journal assets not ready",ready)
            val state=JSONObject(eval(scenario,"""JSON.stringify((()=>{const r=GFJournalReadOnlyV3.create(GPV3V3Host);const a=r.read();return {all:a,day:r.filterDay(a,'2026-11-23'),month:r.monthSummary(a,'2026-11'),home:r.forHome(a,'2026-11-23')}})())"""))
            val all=state.getJSONObject("all")
            val rows=all.getJSONArray("rows")
            val meal=(0 until rows.length()).map{rows.getJSONObject(it)}.single{it.getString("kind")=="meal"}
            assertTrue(meal.isNull("meal"))
            assertEquals("Еда · подтверждение противоречиво",meal.getString("description"))
            assertEquals("Факт приёма не подтверждён: не включён в итог",meal.getString("detail"))
            assertEquals(1,rows.length())
            for(summary in listOf(state.getJSONObject("day").getJSONObject("summary"),state.getJSONObject("month"),state.getJSONObject("home").getJSONObject("summary"))){
                assertEquals(0,summary.getInt("meals"))
                assertEquals(1,summary.getInt("unconfirmedMeals"))
                assertEquals(0.0,summary.getDouble("carbs"),0.0)
            }
        }
        ret017VerifyFixtureUnchanged(rev,stored)
    }
'''
methods=["ret017Q03ContradictoryMealIsNotCounted","ret017ActualJournalContradictionHasNoConfirmedLabelOrTotals"]
assert old.rstrip().endswith("}") and all(m not in old for m in methods)
test.write_text(old.rstrip()[:-1]+addition+"\n}\n")
# Two new actual reader scenarios plus all 3 existing legacy/missing-profile Q03 checks.
sel=repo/"qa-transfer/q17/integration/tests.json"
sel.write_text(json.dumps({"org.glukopapa.v3.m00.Q03AndroidReadOnlyTest":["q03RoutesAreAllowlistedAndNetworkDisabled","q03WebViewReadsOneStorageRevisionWithoutWrites","q03MissingProfileFailsClosedNoDemoRecords"]+methods}))
print(json.dumps({"scope":"reader-only QA candidate, actual native WebViews, synthetic contradicted snapshots","selected":5,"q03":sha(assets/"q03/gf_normalized_facts_v3.js"),"journal":sha(assets/"m02/gf_journal_readonly_shared.js"),"test":sha(test)}))
