#!/usr/bin/env python3
"""Prepared test-only overlay for EDIT-CONTEXT-007. Do not start while other heavy CI is active.
No application edits; synthetic note changes only."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_ret017_strict_confirmation_candidate.py")],check=True)
main=root/"app/src/main/java/org/glukopapa/v3/m00"
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(main/"GfV3CorrectionWriter.kt")=="09115c636a7344f7b78a30d79883a982d91a3f74a3a341a6869f757cc43ab42a"
assert sha(main/"GfV3TrustedJournalEdit.kt")=="5dc8d16f29281f67c3245de98878f2ff3f31821381ee30c54924b9cfb9918917"
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q04NativeDraftsInstrumentedTest.kt"
old=test.read_text()
addition=r'''
    private fun ret017EditFixture(sid:String):Long{
        val facts=acceptedMealFacts(nativeStorage())
        val p=confirmedMealPlate()
        val r1=facts.plan(sid,p,"$sid-plan",currentRevision(),mealTime).getLong("revision")
        val r2=facts.start(sid,p,"$sid-start",r1,mealTime).getLong("revision")
        return facts.confirmActual(sid,p,p,"$sid-event","$sid-complete",r2,true,mealTime,mealTime).getLong("revision")
    }
    private fun ret017EditIntent(sid:String,rev:Long,version:Int,note:String)=JSONObject()
        .put("type","JOURNAL_EDIT_INTENT_V1").put("source","M01_JOURNAL")
        .put("profileId","qa-q04").put("ownerModule","GFNutrition").put("timeZone","UTC")
        .put("kind","meal").put("recordId",sid).put("expectedRevision",rev)
        .put("expectedRecordVersion",version).put("reason","Synthetic note correction")
        .put("changes",JSONObject().put("items","Гречка|100|г").put("note",note))
    private fun ret017EditAdapter()=GfV3TrustedJournalOwnerAdapter(helper,GfV3CorrectionWriter(helper),"GFNutrition")
    private fun ret017EditRecalculator(hook:()->Unit)=object:GfV3TrustedJournalEdit.MealRecalculator{
        override fun recalculate(itemsText:String,original:JSONObject):JSONObject{
            val plate=JSONObject(original.getJSONObject("actualPlate").toString())
            hook()
            return plate
        }
    }

    @Test fun ret017EditSameRevisionRestoreMustInvalidatePendingCorrection(){
        val sid="ret017-edit-epoch";val rev=ret017EditFixture(sid)
        val prior=ret017StoredSession(sid).toString()
        val snapshot=GfV3EncryptedSnapshot(ctx,helper)
        val pass="synthetic-edit-epoch-qa".toCharArray()
        val bytes=snapshot.createEncrypted(pass)
        try{
            var restored=false
            val result=runCatching{ret017EditAdapter().apply(ret017EditIntent(sid,rev,0,"pending synthetic note"),
                ret017EditRecalculator{snapshot.restoreEncrypted(bytes,pass,rev);restored=true;assertEquals(rev,currentRevision())})}
            assertTrue("Restore must actually execute during preview",restored)
            assertTrue("Pending edit survived same-revision restore: "+result.getOrNull(),result.isFailure)
            assertEquals("RESTORE_EPOCH_CHANGED",result.exceptionOrNull()?.message)
            assertEquals(rev,currentRevision());assertEquals(prior,ret017StoredSession(sid).toString())
            assertEquals(0L,count("v3_record_corrections"));assertEquals(1L,count("v3_events"))
        }finally{bytes.fill(0);pass.fill(' ')}
    }

    @Test fun ret017EditFreshAfterSameRevisionRestoreControl(){
        val sid="ret017-edit-fresh";val rev=ret017EditFixture(sid)
        val snapshot=GfV3EncryptedSnapshot(ctx,helper)
        val pass="synthetic-edit-fresh-qa".toCharArray()
        val bytes=snapshot.createEncrypted(pass)
        try{
            snapshot.restoreEncrypted(bytes,pass,rev)
            val result=ret017EditAdapter().apply(ret017EditIntent(sid,rev,0,"fresh synthetic note"),ret017EditRecalculator{})
            assertTrue(result.getBoolean("applied"));assertEquals(rev+1,currentRevision())
            assertEquals("fresh synthetic note",ret017StoredSession(sid).getString("note"))
            assertEquals(1L,count("v3_record_corrections"));assertEquals(1L,count("v3_events"))
        }finally{bytes.fill(0);pass.fill(' ')}
    }

    @Test fun ret017EditRestoredDifferentPayloadSameRevisionMustReject(){
        val sid="ret017-edit-fork";val rev=ret017EditFixture(sid)
        val snapshot=GfV3EncryptedSnapshot(ctx,helper)
        val pass="synthetic-edit-fork-qa".toCharArray()
        val base=snapshot.createEncrypted(pass)
        var forkA:ByteArray?=null
        try{
            val a=ret017EditAdapter().apply(ret017EditIntent(sid,rev,0,"synthetic branch A"),ret017EditRecalculator{})
            assertTrue(a.getBoolean("applied"));val forkRevision=currentRevision()
            val savedA=ret017StoredSession(sid).toString()
            val bytes=snapshot.createEncrypted(pass);forkA=bytes
            snapshot.restoreEncrypted(base,pass,forkRevision)
            assertEquals(rev,currentRevision())
            val b=ret017EditAdapter().apply(ret017EditIntent(sid,rev,0,"synthetic branch B"),ret017EditRecalculator{})
            assertTrue(b.getBoolean("applied"));assertEquals(forkRevision,currentRevision())
            assertNotEquals(savedA,ret017StoredSession(sid).toString())
            var restored=false
            val result=runCatching{ret017EditAdapter().apply(ret017EditIntent(sid,forkRevision,1,"pending branch B note"),
                ret017EditRecalculator{snapshot.restoreEncrypted(bytes,pass,forkRevision);restored=true
                    assertEquals(forkRevision,currentRevision());assertEquals(savedA,ret017StoredSession(sid).toString())})}
            assertTrue("Restore must actually execute during preview",restored)
            assertTrue("Stale edit applied to different restored payload: "+result.getOrNull(),result.isFailure)
            assertEquals("RESTORE_EPOCH_CHANGED",result.exceptionOrNull()?.message)
            assertEquals(forkRevision,currentRevision());assertEquals(savedA,ret017StoredSession(sid).toString())
            assertEquals(1L,count("v3_record_corrections"));assertEquals(1L,count("v3_events"))
        }finally{base.fill(0);forkA?.fill(0);pass.fill(' ')}
    }
'''
methods=["ret017EditSameRevisionRestoreMustInvalidatePendingCorrection","ret017EditFreshAfterSameRevisionRestoreControl","ret017EditRestoredDifferentPayloadSameRevisionMustReject"]
assert old.rstrip().endswith("}") and "private fun ret017StoredSession" in old and all(m not in old for m in methods)
test.write_text(old.rstrip()[:-1]+addition+"\n}\n")
sel=repo/"qa-transfer/q17/integration/tests.json"
sel.write_text(json.dumps({"org.glukopapa.v3.m00.Q04NativeDraftsInstrumentedTest":methods}))
print(json.dumps({"scope":"3 test-only native correction restore scenarios; no app changes","testSha256":sha(test),"selected":methods}))
