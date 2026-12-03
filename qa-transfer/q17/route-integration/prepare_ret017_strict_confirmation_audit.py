#!/usr/bin/env python3
"""Synthetic tests of strict Boolean confirmation at native boundaries.
No changes to app source, registry grants, clinical calculations or UI."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_ret017_readconfirm_candidate.py")],check=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
main=root/"app/src/main/java/org/glukopapa/v3/m00"
expected={"GfV3DomainWriter.kt":"73bd437178dc0a46cf11915494d0e637b23a847f3d6b381004ebf6ad1ec3f912","GfV3CorrectionWriter.kt":"c03ba61d00b4e26cce0fc4b44b64b0c7f73a8cd6ad96ea41a4776c258e9d0b2d","GfV3TrustedJournalEdit.kt":"9692e9c4195417fa3334fd62d4f487897c0e62ed430a0264a7a40c55d1211152"}
for n,h in expected.items():assert sha(main/n)==h,(n,sha(main/n))
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q04NativeDraftsInstrumentedTest.kt"
assert sha(test)=="b3c46ec0599a11d3edff905897419e4ee7cc7ac25d0a025bfae2b02a5ca4fb70"
old=test.read_text()
addition=r'''
    @Test fun ret017StringConfirmationMustNotCreateMealFact(){
        val storage=nativeStorage()
        val facts=acceptedMealFacts(storage)
        val p=confirmedMealPlate()
        val sid="ret017-bool-string"
        val r1=facts.plan(sid,p,"ret017-bool-plan",currentRevision(),mealTime).getLong("revision")
        val r2=facts.start(sid,p,"ret017-bool-start",r1,mealTime).getLong("revision")
        val prior=ret017StoredSession(sid).toString()
        val bound=GfV3NativeModuleGateway(storage,GfV3NativeWriter(helper),GfV3CorrectionWriter(helper),helper).bindInstalledAdapter("GFNutrition")
        val context=bound.captureQ04MealFlowContext()
        val payload=JSONObject().put("sessionId",sid).put("status","completed").put("startedAtUtc",mealTime)
            .put("plannedPlate",p).put("actualPlate",p).put("actualEventId","ret017-bool-event")
            .put("userConfirmed","true").put("confirmedAtUtc",mealTime).put("nutritionVerification","ESTIMATED_NOT_SKU_VERIFIED")
        val result=runCatching{bound.appendQ04MealFlow(context,"ret017-bool-complete",r2,payload)}
        assertTrue("Non-Boolean confirmation was accepted by native writer: "+result.getOrNull(),result.isFailure)
        assertEquals("ACTUAL_PLATE_CONFIRMATION_REQUIRED",result.exceptionOrNull()?.message)
        ret017RequireUnchanged(sid,r2,prior)
    }

    @Test fun ret017StringConfirmationCannotAuthorizeCorrection(){
        val storage=nativeStorage()
        val facts=acceptedMealFacts(storage)
        val p=confirmedMealPlate()
        val sid="ret017-bool-edit"
        val r1=facts.plan(sid,p,"ret017-be-plan",currentRevision(),mealTime).getLong("revision")
        val r2=facts.start(sid,p,"ret017-be-start",r1,mealTime).getLong("revision")
        val r3=facts.confirmActual(sid,p,p,"ret017-be-event","ret017-be-complete",r2,true,mealTime,mealTime).getLong("revision")
        // Deliberately corrupted synthetic row, not a production writer or restore.
        val bad=ret017StoredSession(sid).put("userConfirmed","true").toString()
        helper.writableDatabase.execSQL("UPDATE v3_meal_sessions SET payload_json=? WHERE session_id=?",arrayOf(bad,sid))
        val result=runCatching{GfV3CorrectionWriter(helper).apply("GFNutrition","mealSessions",sid,
            "ret017-be-correction","ret017-be-key",r3,0,JSONObject().put("note","Synthetic review"),
            "Synthetic confirmation check","OWNER_MANUAL")}
        assertTrue("Non-Boolean confirmation was accepted by correction writer: "+result.getOrNull(),result.isFailure)
        assertEquals("MEAL_NOT_COMPLETED",result.exceptionOrNull()?.message)
        assertEquals(r3,currentRevision())
        assertEquals(bad,ret017StoredSession(sid).toString())
        assertEquals(0L,count("v3_record_corrections"))
        assertEquals(1L,count("v3_events"))
    }

    @Test fun ret017StringConfirmationCannotAuthorizeJournalEditPreparation(){
        val p=confirmedMealPlate()
        val original=JSONObject().put("sessionId","ret017-edit-intent").put("status","completed")
            .put("startedAtUtc",mealTime).put("confirmedAtUtc",mealTime).put("plannedPlate",p)
            .put("actualPlate",p).put("actualEventId","ret017-edit-event").put("userConfirmed","true")
        val intent=JSONObject().put("type","JOURNAL_EDIT_INTENT_V1").put("source","M01_JOURNAL")
            .put("profileId","qa-q04").put("ownerModule","GFNutrition").put("timeZone","UTC")
            .put("kind","meal").put("recordId","ret017-edit-intent").put("expectedRevision",0)
            .put("expectedRecordVersion",0).put("reason","Synthetic test")
            .put("changes",JSONObject().put("items","Гречка|100|г"))
        var recalculated=false
        val recalc=object:GfV3TrustedJournalEdit.MealRecalculator{
            override fun recalculate(itemsText:String,original:JSONObject):JSONObject {
                recalculated=true
                return JSONObject(p.toString())
            }
        }
        val result=runCatching{GfV3TrustedJournalEdit.prepare(intent,original,"GFNutrition","qa-q04","UTC",recalc)}
        assertEquals("MEAL_NOT_CONFIRMED",result.exceptionOrNull()?.message)
        assertFalse("Contradictory confirmation reached recalculation",recalculated)
    }
'''
methods=["ret017StringConfirmationMustNotCreateMealFact","ret017StringConfirmationCannotAuthorizeCorrection","ret017StringConfirmationCannotAuthorizeJournalEditPreparation"]
assert old.rstrip().endswith("}") and all(m not in old for m in methods)
test.write_text(old.rstrip()[:-1]+addition+"\n}\n")
sel=repo/"qa-transfer/q17/integration/tests.json"
sel.write_text(json.dumps({"org.glukopapa.v3.m00.Q04NativeDraftsInstrumentedTest":methods+["acceptedNativeActualMealPublishesOneJournalFactAndIdempotentReplay","confirmedActualMealSurvivesEncryptedBackupRestore"]}))
print(json.dumps({"scope":"test-only synthetic native type negative controls; no app changes","selected":5,"testSha256":sha(test),"nativeSourceHashes":expected}))
