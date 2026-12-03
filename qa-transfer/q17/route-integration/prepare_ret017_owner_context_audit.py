#!/usr/bin/env python3
"""QA-only RET-017 negative controls on the pinned ordinary source.
No application source, grants, approved HTML, or treatment calculations are modified.
The restore test is a prospective acceptance gate; failure must be preserved.
"""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_profile_loss_recheck.py")],check=True)
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q04NativeDraftsInstrumentedTest.kt"
assert hashlib.sha256(test.read_bytes()).hexdigest()=="99a732c7e44895c57a0dd0381961bfccbd8f9184eb7b023a06cc89a3984a3d69"
old=test.read_text()
addition=r'''
    @Test fun ret017AcceptedWriterRejectsUnconfirmedActualFact(){
        val storage=nativeStorage()
        val facts=acceptedMealFacts(storage)
        val plate=confirmedMealPlate()
        val r1=facts.plan("ret017-denied-session",plate,"ret017-denied-plan",currentRevision(),mealTime).getLong("revision")
        val r2=facts.start("ret017-denied-session",plate,"ret017-denied-start",r1,mealTime).getLong("revision")
        val e=runCatching {
            facts.confirmActual("ret017-denied-session",plate,plate,"ret017-denied-event","ret017-denied-confirm",r2,false,mealTime,mealTime)
        }.exceptionOrNull()
        assertTrue("Native owner confirmation must be required even with accepted writer",e is SecurityException)
        assertEquals("Q04_ACTUAL_OWNER_CONFIRMATION_REQUIRED",e?.message)
        assertEquals(r2,currentRevision())
        assertEquals(0L,count("v3_events"))
        assertEquals(1L,count("v3_meal_sessions"))
    }

    @Test fun ret017DraftCannotBePromotedBySourceRename(){
        val storage=nativeStorage()
        val facts=acceptedMealFacts(storage)
        drafts.save(command("plate",plate(),currentRevision(),"ret017-raw-draft"))
        val snapshot=drafts.readPlateForQ17()
        val revision=currentRevision()
        val forged=JSONObject(snapshot.toString()).put("source","GFNutrition")
        val e=runCatching {
            facts.plan("ret017-forged-session",forged,"ret017-forged-plan",revision,mealTime)
        }.exceptionOrNull()
        assertTrue(e is IllegalArgumentException)
        assertEquals("PLATE_SCHEMA_INVALID",e?.message)
        assertEquals(revision,currentRevision())
        assertEquals(0L,count("v3_events"))
        assertEquals(0L,count("v3_meal_sessions"))
    }

    @Test fun ret017SameRevisionRestoreFreshOwnerActionControl(){
        val storage=nativeStorage()
        val facts=acceptedMealFacts(storage)
        val plate=confirmedMealPlate()
        val session="ret017-fresh-session"
        val r1=facts.plan(session,plate,"ret017-fresh-plan",currentRevision(),mealTime).getLong("revision")
        val r2=facts.start(session,plate,"ret017-fresh-start",r1,mealTime).getLong("revision")
        val epoch=storage.readShellStamp().getLong("restoreEpoch")
        val pass="ret017-fresh-qa-passphrase".toCharArray()
        val snapshot=GfV3EncryptedSnapshot(ctx,helper)
        val bytes=snapshot.createEncrypted(pass)
        try {
            snapshot.restoreEncrypted(bytes,pass,r2)
            assertEquals(r2,currentRevision())
            assertTrue(storage.readShellStamp().getLong("restoreEpoch")>epoch)
            assertEquals(0L,count("v3_events"))
            // Fresh trusted native action after restore, with fixture-only registry already restored.
            val native=GfV3NativeModuleGateway(storage,GfV3NativeWriter(helper),GfV3CorrectionWriter(helper),helper)
            val fresh=GfV3Q04MealFacts(native.bindInstalledAdapter("GFNutrition"))
            val result=fresh.confirmActual(session,plate,plate,"ret017-fresh-event","ret017-fresh-confirm",r2,true,mealTime,mealTime)
            assertTrue(result.getBoolean("created"))
            assertEquals(1L,count("v3_events"))
            assertEquals(r2+1,currentRevision())
        }finally{bytes.fill(0);pass.fill('\u0000')}
    }

    @Test fun ret017SameRevisionRestoreMustInvalidatePendingOldOwnerAction(){
        val storage=nativeStorage()
        val facts=acceptedMealFacts(storage)
        val plate=confirmedMealPlate()
        val session="ret017-old-session"
        val r1=facts.plan(session,plate,"ret017-old-plan",currentRevision(),mealTime).getLong("revision")
        val r2=facts.start(session,plate,"ret017-old-start",r1,mealTime).getLong("revision")
        val oldEpoch=storage.readShellStamp().getLong("restoreEpoch")
        // Capture the old action data, deliberately delay its invocation until after restore.
        // A revision alone cannot distinguish the two restore generations.
        val delayed={ facts.confirmActual(session,plate,plate,"ret017-old-event","ret017-old-confirm",r2,true,mealTime,mealTime) }
        val pass="ret017-old-qa-passphrase".toCharArray()
        val snapshot=GfV3EncryptedSnapshot(ctx,helper)
        val bytes=snapshot.createEncrypted(pass)
        try {
            snapshot.restoreEncrypted(bytes,pass,r2)
            assertEquals(r2,currentRevision())
            assertTrue(storage.readShellStamp().getLong("restoreEpoch")>oldEpoch)
            assertEquals(0L,count("v3_events"))
            val attempt=runCatching { delayed() }
            assertTrue("Old pending owner action was not rejected after same-revision restore; receipt="+attempt.getOrNull()+" events="+count("v3_events"),attempt.isFailure)
            val reason=attempt.exceptionOrNull()?.message.orEmpty()
            assertTrue("Reject for changed context, not unrelated failure: "+reason,
                reason.contains("RESTORE_EPOCH_CHANGED") || reason.contains("CONTEXT_CHANGED"))
            assertEquals(r2,currentRevision())
            assertEquals(0L,count("v3_events"))
        }finally{bytes.fill(0);pass.fill('\u0000')}
    }
'''
methods=["ret017AcceptedWriterRejectsUnconfirmedActualFact","ret017DraftCannotBePromotedBySourceRename","ret017SameRevisionRestoreFreshOwnerActionControl","ret017SameRevisionRestoreMustInvalidatePendingOldOwnerAction"]
assert old.rstrip().endswith("}") and all(m not in old for m in methods)
test.write_text(old.rstrip()[:-1]+addition+"\n}\n")
(repo/"qa-transfer/q17/integration/tests.json").write_text(json.dumps({"org.glukopapa.v3.m00.Q04NativeDraftsInstrumentedTest":methods}))
print(json.dumps({"scope":"QA-only negative controls, future native context gate","testSha256":hashlib.sha256(test.read_bytes()).hexdigest(),"selected":methods}))
