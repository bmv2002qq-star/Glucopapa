#!/usr/bin/env python3
"""Isolated Q17 candidate: exact review patch and synthetic native controls."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_ret017_owner_context_audit.py")],check=True)
main=root/"app/src/main/java/org/glukopapa/v3/m00"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def edit(name,before,after,pairs):
    p=main/name
    assert sha(p)==before,(name,sha(p))
    s=p.read_text()
    for a,b,n in pairs:
        assert s.count(a)==n,(name,a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s)
    assert sha(p)==after,(name,sha(p),after)
edit("GfV3NativeModuleGateway.kt","d9d7332c0404bee017aa1fd0ded77de2f303f476353e810eb1c1ceeb9ea85d19","1e7934574ddbfd1eefb20b4d6f004baa4a3a5dcb094d5b88844b25c92719e868",[
("/** Native-only entry point","""/** An adapter binding is valid only for the captured profile and restore generation.
 * Create a new native binding after restore; never capture a fresh generation for an old pending UI action.
 * This is not proof of a specific owner dialog or a persisted action token.
 */
internal data class GfV3MealFlowContext(val profileId:String,val restoreEpoch:Long)

/** Native-only entry point""",1),
("        fun append(role: String, idempotencyKey: String, expectedRevision: Long, payload: JSONObject,","""        internal fun captureQ04MealFlowContext():GfV3MealFlowContext {
            if(moduleId!="GFNutrition") throw SecurityException("Q04_WRONG_NATIVE_OWNER")
            val stamp=storage.readShellStamp()
            check(!stamp.isNull("profileId")){"Q04_PROFILE_REQUIRED"}
            return GfV3MealFlowContext(stamp.getString("profileId"),stamp.getLong("restoreEpoch"))
        }
        internal fun appendQ04MealFlow(context:GfV3MealFlowContext,key:String,revision:Long,payload:JSONObject):JSONObject =
            nativeWriter.appendQ04MealFlow(moduleId,context,key,revision,payload)

        fun append(role: String, idempotencyKey: String, expectedRevision: Long, payload: JSONObject,""",1)])
edit("GfV3Q04MealFacts.kt","3af70e8a15f49d3f9489b9d70f705f79566d20296884ba5f5c813323eb803154","9d051b154c2979bc79626d8878d61a5c6350b97521f3fad37bdf8381b3c3e78c",[
("    private fun checkPlan(plan:JSONObject)","""    // The binding is created by trusted native wiring. A restore invalidates the entire binding.
    // The eventual owner UI must bind its reviewed immutable payload and revision separately.
    private val context=bound.captureQ04MealFlowContext()

    private fun checkPlan(plan:JSONObject)""",1),
('return bound.append("mealFlow",idempotencyKey,expectedRevision,','return bound.appendQ04MealFlow(context,idempotencyKey,expectedRevision,',3)])
edit("GfV3NativeWriter.kt","ccf7b61695de85ae247c628fd0b756b06547d11ca3bff8f0e796d411782579d4","11fe8cac1d2246d10b3d9154f52d8625ebcde2b545fb57771c0438ad09b4bfc1",[
("    internal fun appendMealTiming(moduleId: String, key: String, source: GfV3MealTimingSource,","""    internal fun appendQ04MealFlow(moduleId:String,context:GfV3MealFlowContext,key:String,revision:Long,payload:JSONObject):JSONObject =
        GfV3RestoreFence.requireCurrent(context.restoreEpoch) {
            if(moduleId!="GFNutrition")throw SecurityException("Q04_WRONG_NATIVE_OWNER")
            synchronized(mutex) {
                extended.append(moduleId,"mealFlow",key,revision,JSONObject(payload.toString()),expectedMealProfile=context.profileId)
            }
        }

    internal fun appendMealTiming(moduleId: String, key: String, source: GfV3MealTimingSource,""",1),
('        if(role in setOf("mealFlow","conditionWriter","settingsWriter","syncWriter"))','''        if(role=="mealFlow"&&trustedNativeModule=="GFNutrition")
            throw SecurityException("Q04_MEAL_CONTEXT_REQUIRED")
        if(role in setOf("mealFlow","conditionWriter","settingsWriter","syncWriter"))''',1)])
edit("GfV3DomainWriter.kt","5de3fde3f83a53d1d9f98e277b3a3e830079b3465d9e65b20ee47edb00bcd1c3","58ae4406467e4e719b34e9c93b1fed7f71babcf5d7a1148204ee74f8dc03d7d9",[
("q14ProtocolProfile:String? = null, q07ProtocolProfile:String? = null): JSONObject = synchronized(lock) {","q14ProtocolProfile:String? = null, q07ProtocolProfile:String? = null, expectedMealProfile:String? = null): JSONObject = synchronized(lock) {",1),
('            val profileId=m.second ?: throw IllegalStateException("PROFILE_UNCONFIGURED")','''            val profileId=m.second ?: throw IllegalStateException("PROFILE_UNCONFIGURED")
            if(role=="mealFlow"&&module=="GFNutrition") {
                if(expectedMealProfile==null)throw SecurityException("Q04_MEAL_CONTEXT_REQUIRED")
                check(expectedMealProfile==profileId){"Q04_MEAL_PROFILE_CONTEXT_CHANGED"}
            }''',1),
("SELECT profile_id,domain,record_id,fingerprint,revision FROM v3_extended_receipts WHERE idempotency_key=?","SELECT profile_id,domain,record_id,fingerprint,revision,source_module FROM v3_extended_receipts WHERE idempotency_key=?",1),
("if(c.moveToFirst()) listOf(c.getString(0),c.getString(1),c.getString(2),c.getString(3),c.getLong(4).toString()) else null","if(c.moveToFirst()) listOf(c.getString(0),c.getString(1),c.getString(2),c.getString(3),c.getLong(4).toString(),c.getString(5)) else null",1),
("            if(prior!=null) {\n                if(prior[0]",'''            if(prior!=null) {
                if(role=="mealFlow"&&prior[5]!=module)throw SecurityException("MEAL_RECEIPT_OWNER_MISMATCH")
                if(prior[0]''',1)])
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q04NativeDraftsInstrumentedTest.kt"
assert sha(test)=="0f5998a66a2b4e36396358aa0c229d24d4d2fdeeb17fc9fc145c3282ad879429"
old=test.read_text()
addition=r'''
    @Test fun ret017GenericMealFlowCannotBypassContext(){
        val storage=nativeStorage()
        acceptedMealFacts(storage)
        val gateway=GfV3NativeModuleGateway(storage,GfV3NativeWriter(helper),GfV3CorrectionWriter(helper),helper)
        val r=currentRevision()
        val payload=JSONObject().put("sessionId","ret017-generic-session").put("status","planned")
            .put("startedAtUtc",mealTime).put("plannedPlate",confirmedMealPlate())
        val failure=runCatching{gateway.bindInstalledAdapter("GFNutrition").append("mealFlow","ret017-generic-key",r,payload)}.exceptionOrNull()
        assertTrue(failure is SecurityException)
        assertEquals("Q04_MEAL_CONTEXT_REQUIRED",failure?.message)
        assertEquals(r,currentRevision())
        assertEquals(0L,count("v3_meal_sessions"))
    }

    @Test fun ret017ChangedProfileCannotUseOldBinding(){
        val storage=nativeStorage()
        val facts=acceptedMealFacts(storage)
        val r=currentRevision()
        helper.writableDatabase.execSQL("UPDATE v3_meta SET profile_id='qa-ret017-other',timezone='UTC' WHERE id=1")
        assertEquals(r,currentRevision())
        val failure=runCatching{facts.plan("ret017-profile-session",confirmedMealPlate(),"ret017-profile-key",r,mealTime)}.exceptionOrNull()
        assertEquals("Q04_MEAL_PROFILE_CONTEXT_CHANGED",failure?.message)
        assertEquals(r,currentRevision())
        assertEquals(0L,count("v3_meal_sessions"))
    }

    @Test fun ret017ReceiptCannotBeReplayedByDifferentOwner(){
        val storage=nativeStorage()
        val facts=acceptedMealFacts(storage)
        val p=confirmedMealPlate()
        val r=currentRevision()
        val first=facts.plan("ret017-receipt-session",p,"ret017-receipt-key",r,mealTime)
        val replay=facts.plan("ret017-receipt-session",p,"ret017-receipt-key",r,mealTime)
        assertTrue(first.getBoolean("created"))
        assertFalse(replay.getBoolean("created"))
        val now=currentRevision()
        helper.writableDatabase.execSQL("UPDATE v3_module_registry SET status='OWNER_INTEGRATION_ACCEPTED',feature_enabled=1,write_roles_json='[\"mealFlow\"]' WHERE module_id='GFMealFlow'")
        val payload=JSONObject().put("sessionId","ret017-receipt-session").put("status","planned")
            .put("startedAtUtc",mealTime).put("plannedPlate",p)
        val gateway=GfV3NativeModuleGateway(storage,GfV3NativeWriter(helper),GfV3CorrectionWriter(helper),helper)
        val failure=runCatching{gateway.bindInstalledAdapter("GFMealFlow").append("mealFlow","ret017-receipt-key",r,payload)}.exceptionOrNull()
        assertTrue(failure is SecurityException)
        assertEquals("MEAL_RECEIPT_OWNER_MISMATCH",failure?.message)
        assertEquals(now,currentRevision())
        assertEquals(1L,count("v3_meal_sessions"))
        assertEquals(1L,count("v3_extended_receipts"))
        assertEquals(0L,count("v3_events"))
    }
'''
newmethods=["ret017GenericMealFlowCannotBypassContext","ret017ChangedProfileCannotUseOldBinding","ret017ReceiptCannotBeReplayedByDifferentOwner"]
assert old.rstrip().endswith("}") and all(m not in old for m in newmethods)
test.write_text(old.rstrip()[:-1]+addition+"\n}\n")
methods=["ret017AcceptedWriterRejectsUnconfirmedActualFact","ret017DraftCannotBePromotedBySourceRename","ret017SameRevisionRestoreFreshOwnerActionControl","ret017SameRevisionRestoreMustInvalidatePendingOldOwnerAction"]+newmethods
existing={
"Q04NativeDraftsInstrumentedTest":["acceptedNativeActualMealPublishesOneJournalFactAndIdempotentReplay","actualMealRejectsUnsupportedVerificationClaim","actualMealRequiresNativeOwnerConfirmationAndAcceptedRegistry","confirmedActualMealSurvivesEncryptedBackupRestore","draftCommitsSingleRevisionNoMedicalFacts","idempotencyRejectsReplayAndStaleRevision","sameRevisionRestoreAndProfileSwitchRejectOldDraftCommands","q17NativeDraftHandoffPreservesSourceAndRejectsStaleContext"]+methods,
"Q04WebViewSmokeInstrumentedTest":["approvedNutritionHtmlUsesOnlyNativeDraftBridge","openPlateIsReadOnlyAndRejectsSaveAfterSameRevisionEncryptedRestore"],
"Q17FactLinkInstrumentedTest":["q17ToGFStorageToQ13RequiresExplicitConfirmationAndKeepsOriginalFacts","unfinishedMealCannotBindAndExistingInjectionIsIndependent","lookupAndConfirmationFailClosedForImproperModuleScopeOrProfile","encryptedRestoreKeepsLinkAndInvalidatesTheOldConfirmationAndReader","correctionsOnEitherFactInvalidateOnlyAssociationUntilReconfirmation","staleRestoreRevisionCannotDiscardNewlyConfirmedAssociation","missingLinkAuditIsNotAcceptedByQ13OrReplayed","wrongLinkAuditOwnerIsNotAcceptedByQ13","twoDistinctInjectionsWithIdenticalMetadataAreNeverMerged","q17NativeReadContextPreservesDraftAndAuthorizedJournal"]}
assert sum(map(len,existing.values()))==27
(repo/"qa-transfer/q17/integration/tests.json").write_text(json.dumps({"org.glukopapa.v3.m00."+k:v for k,v in existing.items()}))
print(json.dumps({"scope":"isolated context guard candidate; no runtime UI or grant activation","newTests":newmethods,"selected":27,"testSha256":sha(test)}))
