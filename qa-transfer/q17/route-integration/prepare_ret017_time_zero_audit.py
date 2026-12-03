#!/usr/bin/env python3
"""QA-only factual time and empty-plate contract controls on verified guard candidate.
No app source, permissions, formula or UI changes.
"""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_ret017_context_guard_candidate.py")],check=True)
main=root/"app/src/main/java/org/glukopapa/v3/m00/GfV3DomainWriter.kt"
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q04NativeDraftsInstrumentedTest.kt"
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(main)=="58ae4406467e4e719b34e9c93b1fed7f71babcf5d7a1148204ee74f8dc03d7d9"
assert sha(test)=="f1ee4349c69bf44cd8e743036e9523cc6bc253280b73d1b9dd9bfd0b6f26787a"
old=test.read_text()
addition=r'''
    private fun ret017StoredSession(sid:String):JSONObject =
        helper.readableDatabase.rawQuery("SELECT payload_json FROM v3_meal_sessions WHERE session_id=?",arrayOf(sid)).use{
            assertTrue(it.moveToFirst()); JSONObject(it.getString(0))
        }

    private fun ret017RequireUnchanged(sid:String,revision:Long,prior:String){
        assertEquals(revision,currentRevision())
        assertEquals(prior,ret017StoredSession(sid).toString())
        assertEquals(1L,count("v3_meal_sessions"))
        assertEquals(2L,count("v3_meal_history"))
        assertEquals(2L,count("v3_extended_receipts"))
        assertEquals(0L,count("v3_events"))
    }

    @Test fun ret017TimeEndBeforeStartMustReject(){
        val storage=nativeStorage();val facts=acceptedMealFacts(storage);val p=confirmedMealPlate()
        val sid="ret017-time-before";val start="2026-11-24T13:30:00Z";val end="2026-11-24T13:29:59Z"
        val r1=facts.plan(sid,p,"ret017-tb-plan",currentRevision(),start).getLong("revision")
        val r2=facts.start(sid,p,"ret017-tb-start",r1,start).getLong("revision")
        val prior=ret017StoredSession(sid).toString()
        val result=runCatching{facts.confirmActual(sid,p,p,"ret017-tb-event","ret017-tb-confirm",r2,true,start,end)}
        assertTrue("End before start unexpectedly committed; receipt="+result.getOrNull()+" events="+count("v3_events"),result.isFailure)
        assertEquals("MEAL_END_BEFORE_START",result.exceptionOrNull()?.message)
        ret017RequireUnchanged(sid,r2,prior)
    }

    @Test fun ret017TimeConfirmedStartCannotReplaceRecordedStart(){
        val storage=nativeStorage();val facts=acceptedMealFacts(storage);val p=confirmedMealPlate()
        val sid="ret017-time-changed";val start="2026-11-24T13:30:00Z";val changed="2026-11-24T13:31:00Z";val end="2026-11-24T13:35:00Z"
        val r1=facts.plan(sid,p,"ret017-tc-plan",currentRevision(),start).getLong("revision")
        val r2=facts.start(sid,p,"ret017-tc-start",r1,start).getLong("revision")
        val prior=ret017StoredSession(sid).toString()
        val result=runCatching{facts.confirmActual(sid,p,p,"ret017-tc-event","ret017-tc-confirm",r2,true,changed,end)}
        assertTrue("Recorded start unexpectedly replaced; receipt="+result.getOrNull()+" events="+count("v3_events"),result.isFailure)
        assertEquals("MEAL_STARTED_AT_CHANGED",result.exceptionOrNull()?.message)
        ret017RequireUnchanged(sid,r2,prior)
    }

    @Test fun ret017TimeValidDistinctPlanStartAndEndReplay(){
        val storage=nativeStorage();val facts=acceptedMealFacts(storage);val p=confirmedMealPlate()
        val sid="ret017-time-valid";val planned="2026-11-24T13:20:00Z";val start="2026-11-24T13:30:00Z";val end="2026-11-24T13:35:00Z"
        val r1=facts.plan(sid,p,"ret017-tv-plan",currentRevision(),planned).getLong("revision")
        val r2=facts.start(sid,p,"ret017-tv-start",r1,start).getLong("revision")
        val result=facts.confirmActual(sid,p,p,"ret017-tv-event","ret017-tv-confirm",r2,true,start,end)
        assertTrue(result.getBoolean("created"))
        val session=ret017StoredSession(sid)
        assertEquals(start,session.getString("startedAtUtc"));assertEquals(end,session.getString("confirmedAtUtc"))
        val journal=storage.readShellPort("journal").getJSONObject("data")
        assertEquals(end,journal.getJSONArray("events").getJSONObject(0).getString("occurredAtUtc"))
        val retry=facts.confirmActual(sid,p,p,"ret017-tv-event","ret017-tv-confirm",r2,true,start,end)
        assertFalse(retry.getBoolean("created"))
        assertEquals(r2+1,currentRevision());assertEquals(1L,count("v3_events"))
        assertEquals(3L,count("v3_meal_history"));assertEquals(3L,count("v3_extended_receipts"))
    }

    @Test fun ret017TimeEqualStartEndAllowed(){
        val storage=nativeStorage();val facts=acceptedMealFacts(storage);val p=confirmedMealPlate()
        val sid="ret017-time-equal"
        val r1=facts.plan(sid,p,"ret017-te-plan",currentRevision(),mealTime).getLong("revision")
        val r2=facts.start(sid,p,"ret017-te-start",r1,mealTime).getLong("revision")
        val result=facts.confirmActual(sid,p,p,"ret017-te-event","ret017-te-confirm",r2,true,mealTime,mealTime)
        assertTrue(result.getBoolean("created"));assertEquals(r2+1,currentRevision());assertEquals(1L,count("v3_events"))
    }

    @Test fun ret017ZeroEmptyActualCurrentContractDiagnostic(){
        // This diagnostic deliberately confirms the known contract limitation.
        // PASS is evidence of the mismatch, NOT a resolution of ZERO-005.
        val storage=nativeStorage();val facts=acceptedMealFacts(storage);val p=confirmedMealPlate()
        val sid="ret017-zero-empty"
        val r1=facts.plan(sid,p,"ret017-ze-plan",currentRevision(),mealTime).getLong("revision")
        val r2=facts.start(sid,p,"ret017-ze-start",r1,mealTime).getLong("revision")
        val prior=ret017StoredSession(sid).toString()
        val empty=JSONObject(p.toString()).put("items",JSONArray()).put("totals",JSONObject()
            .put("count",0).put("amount",0).put("carbs",0).put("protein",0).put("fat",0).put("kcal",0))
        val failure=runCatching{facts.confirmActual(sid,p,empty,"ret017-ze-event","ret017-ze-confirm",r2,true,mealTime,mealTime)}.exceptionOrNull()
        assertEquals("PLATE_ITEMS_INVALID",failure?.message)
        ret017RequireUnchanged(sid,r2,prior)
    }

    @Test fun ret017ZeroAmountCurrentContractDiagnostic(){
        // Current GFPlate.v1 disallows an item with zero amount; don't invent a replacement item.
        val storage=nativeStorage();val facts=acceptedMealFacts(storage);val p=confirmedMealPlate()
        val sid="ret017-zero-amount"
        val r1=facts.plan(sid,p,"ret017-za-plan",currentRevision(),mealTime).getLong("revision")
        val r2=facts.start(sid,p,"ret017-za-start",r1,mealTime).getLong("revision")
        val prior=ret017StoredSession(sid).toString()
        val zero=JSONObject(p.toString())
        val item=zero.getJSONArray("items").getJSONObject(0)
        val totals=zero.getJSONObject("totals")
        for(k in listOf("amount","carbs","protein","fat","kcal")){item.put(k,0);totals.put(k,0)}
        val failure=runCatching{facts.confirmActual(sid,p,zero,"ret017-za-event","ret017-za-confirm",r2,true,mealTime,mealTime)}.exceptionOrNull()
        assertEquals("PLATE_AMOUNT_INVALID",failure?.message)
        ret017RequireUnchanged(sid,r2,prior)
    }
'''
methods=["ret017TimeEndBeforeStartMustReject","ret017TimeConfirmedStartCannotReplaceRecordedStart","ret017TimeValidDistinctPlanStartAndEndReplay","ret017TimeEqualStartEndAllowed","ret017ZeroEmptyActualCurrentContractDiagnostic","ret017ZeroAmountCurrentContractDiagnostic"]
assert old.rstrip().endswith("}") and all(m not in old for m in methods)
test.write_text(old.rstrip()[:-1]+addition+"\n}\n")
(repo/"qa-transfer/q17/integration/tests.json").write_text(json.dumps({"org.glukopapa.v3.m00.Q04NativeDraftsInstrumentedTest":methods}))
assert sha(main)=="58ae4406467e4e719b34e9c93b1fed7f71babcf5d7a1148204ee74f8dc03d7d9"
print(json.dumps({"scope":"two desired negative time gates, two time positive controls, two current zero-contract diagnostics; no runtime edits","selected":methods,"testSha256":sha(test),"writerSha256":sha(main)}))
