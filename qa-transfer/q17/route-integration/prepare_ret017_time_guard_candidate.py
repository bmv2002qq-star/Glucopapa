#!/usr/bin/env python3
"""Exact chronology correction, no grant/schema/formula or UI change."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_ret017_time_zero_audit.py")],check=True)
main=root/"app/src/main/java/org/glukopapa/v3/m00"
p=main/"GfV3DomainWriter.kt"
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(p)=="58ae4406467e4e719b34e9c93b1fed7f71babcf5d7a1148204ee74f8dc03d7d9"
a='                        val t=payload.getString("confirmedAtUtc");requiredUtc(t)\n'
b=a+'''                        // Only the previously recorded actual start may be completed.
                        // Planned and actual start can differ; never rewrite prior facts here.
                        val previousStart=JSONObject(checkNotNull(previous).second).getString("startedAtUtc")
                        val requestedStart=payload.getString("startedAtUtc")
                        requiredUtc(previousStart);requiredUtc(requestedStart)
                        GfV3MealTimeContract.requireCompletion(previousStart,requestedStart,t)
'''
s=p.read_text()
assert s.count(a)==1
p.write_text(s.replace(a,b))
assert sha(p)=="73bd437178dc0a46cf11915494d0e637b23a847f3d6b381004ebf6ad1ec3f912"
h=main/"GfV3MealTimeContract.kt"
assert not h.exists()
h.write_text('''package org.glukopapa.v3.m00

import java.time.Instant

/** Factual chronology only; no calculation or recommendation. */
internal object GfV3MealTimeContract {
    fun requireCompletion(recordedStartUtc:String,requestedStartUtc:String,confirmedAtUtc:String) {
        val start=Instant.parse(recordedStartUtc)
        val requested=Instant.parse(requestedStartUtc)
        val confirmed=Instant.parse(confirmedAtUtc)
        require(requested==start){"MEAL_STARTED_AT_CHANGED"}
        require(!confirmed.isBefore(start)){"MEAL_END_BEFORE_START"}
    }
}
''')
assert sha(h)=="375696509836cea7064979409c580893953037861c0b637f15801c17a6d9fc1e"
sel=repo/"qa-transfer/q17/integration/tests.json"
new=json.loads(sel.read_text())
# Run the six controls, the existing 27 guard tests and 4 actual route tests.
classes={
"Q04NativeDraftsInstrumentedTest":["acceptedNativeActualMealPublishesOneJournalFactAndIdempotentReplay","actualMealRejectsUnsupportedVerificationClaim","actualMealRequiresNativeOwnerConfirmationAndAcceptedRegistry","confirmedActualMealSurvivesEncryptedBackupRestore","draftCommitsSingleRevisionNoMedicalFacts","idempotencyRejectsReplayAndStaleRevision","sameRevisionRestoreAndProfileSwitchRejectOldDraftCommands","q17NativeDraftHandoffPreservesSourceAndRejectsStaleContext","ret017AcceptedWriterRejectsUnconfirmedActualFact","ret017DraftCannotBePromotedBySourceRename","ret017SameRevisionRestoreFreshOwnerActionControl","ret017SameRevisionRestoreMustInvalidatePendingOldOwnerAction","ret017GenericMealFlowCannotBypassContext","ret017ChangedProfileCannotUseOldBinding","ret017ReceiptCannotBeReplayedByDifferentOwner"],
"Q04WebViewSmokeInstrumentedTest":["approvedNutritionHtmlUsesOnlyNativeDraftBridge","openPlateIsReadOnlyAndRejectsSaveAfterSameRevisionEncryptedRestore"],
"Q17FactLinkInstrumentedTest":["q17ToGFStorageToQ13RequiresExplicitConfirmationAndKeepsOriginalFacts","unfinishedMealCannotBindAndExistingInjectionIsIndependent","lookupAndConfirmationFailClosedForImproperModuleScopeOrProfile","encryptedRestoreKeepsLinkAndInvalidatesTheOldConfirmationAndReader","correctionsOnEitherFactInvalidateOnlyAssociationUntilReconfirmation","staleRestoreRevisionCannotDiscardNewlyConfirmedAssociation","missingLinkAuditIsNotAcceptedByQ13OrReplayed","wrongLinkAuditOwnerIsNotAcceptedByQ13","twoDistinctInjectionsWithIdenticalMetadataAreNeverMerged","q17NativeReadContextPreservesDraftAndAuthorizedJournal","q17ActualPlatePauseResumeReadsFreshDraftAndClearsMissingProfile","q17ActualPlateReadsRestoredDraftWithoutReplayingWrites","q17ActualPlateWebViewDeniesExternalNavigationAndStorage","q17ActualQ04RouteDisplaysAndRefreshesNativeDraft"]}
tests={"org.glukopapa.v3.m00."+k:v for k,v in classes.items()}
for k,v in new.items():tests[k].extend(v)
assert sum(map(len,tests.values()))==37
assert all(len(v)==len(set(v)) for v in tests.values())
sel.write_text(json.dumps(tests))
print(json.dumps({"scope":"exact factual time patch, zero diagnostics remain limitations","selected":37,"writerSha256":sha(p),"timeHelperSha256":sha(h)}))
