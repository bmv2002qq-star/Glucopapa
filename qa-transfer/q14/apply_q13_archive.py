"""Narrow overlay on exact Q14 archive anchors; never activate a module or add a grant."""
from pathlib import Path
import sys,hashlib
root=Path(sys.argv[1]); src=root/'main/java/org/glukopapa/v3/m00'; tests=root/'androidTest/java/org/glukopapa/v3/m00'
def replace_once(s,a,b):
    assert s.count(a)==1, (a,s.count(a))
    return s.replace(a,b,1)
marker='    /** Historical replay is always marked as such, including after process reopen or restore. */'
method='''    /** Research-only Q13 access to an explicitly selected historical archive. No current COB. */
    internal fun readHistoricalArchiveForQ13(consumer:String,id:String,expectedProfile:String,expectedAsOf:Instant):Archived=GfV3RestoreFence.capture {
        transaction(false){db->
            check(consumer=="GFMealTimingService"){"Q14_Q13_OWNER_DENIED"}
            val allowed=db.rawQuery("SELECT status,feature_enabled,read_roles_json FROM v3_module_registry WHERE module_id=?",arrayOf(consumer)).use{c->
                c.moveToFirst() && GfV3PortContract.nativeModuleReadAllowed("research",c.getString(0)=="OWNER_INTEGRATION_ACCEPTED",c.getInt(1)==1,roles(c.getString(2)))
            }
            check(allowed){"Q14_Q13_READ_DENIED"}
            permissions(db,false)
            require(GfV3WriteContract.validId(id)){"Q14_ARCHIVE_ID_INVALID"}
            val c=current(db,GfV3RestoreFence.capture{Unit}.first)
            check(c.stamp.profileId==expectedProfile){"Q14_Q13_PROFILE_CHANGED"}
            val archived=readArchive(db,c,id)
            check(archived.replay.snapshot.context.asOf==expectedAsOf){"Q14_Q13_ARCHIVE_TIME_MISMATCH"}
            check(archived.replay.status=="HISTORICAL_RESEARCH_ONLY" && !archived.replay.allowDose && archived.replay.currentCob==null){"Q14_Q13_NOT_HISTORICAL"}
            archived
        }
    }.second
'''
p=src/'GfV3Q14DiagnosticPort.kt'; s=p.read_text(); out=replace_once(s,marker,method+marker); changes=[(p,s,out)]
p=src/'GfV3NativeModuleGateway.kt'; s=p.read_text(); marker='        internal fun readQ14HistoricalArchive(id:String):GfV3Q14DiagnosticPort.Archived = q14.readHistoricalArchive(id)'
method='''        /** Only the dedicated Q13 historical research consumer can use this path. */
        internal fun readQ14HistoricalArchiveForQ13(id:String,expectedProfile:String,expectedAsOf:java.time.Instant):GfV3Q14DiagnosticPort.Archived =
            GfV3Q14DiagnosticPort(helper,"GFMealAbsorption").readHistoricalArchiveForQ13(moduleId,id,expectedProfile,expectedAsOf)'''
changes.append((p,s,replace_once(s,marker,marker+'\n'+method)))
p=tests/'Q14MealEvidenceInstrumentedTest.kt'; s=p.read_text(); marker='        val historical=g.bindInstalledAdapter(owner).readQ14HistoricalArchive("qa-archive-one");assertEquals(a,historical)'
extra='''        // Native Q13 archive-only handoff. No live dose/COB result, no changes to facts.
        val q13=g.bindInstalledAdapter("GFMealTimingService")
        val historyRev=s.revision()
        val profileId=a.replay.snapshot.context.profile
        fun readHistory()=q13.readQ14HistoricalArchiveForQ13("qa-archive-one",profileId,now)
        assertNotNull(runCatching{readHistory()}.exceptionOrNull())
        h.writableDatabase.execSQL("UPDATE v3_module_registry SET status='OWNER_INTEGRATION_ACCEPTED',feature_enabled=1,read_roles_json='[\\"research\\"]' WHERE module_id='GFMealTimingService'")
        assertEquals(a,readHistory());assertNull(readHistory().replay.currentCob);assertFalse(readHistory().replay.allowDose)
        assertNotNull(runCatching{q13.readQ14HistoricalArchiveForQ13("qa-archive-one","qa-other-profile",now)}.exceptionOrNull())
        assertNotNull(runCatching{q13.readQ14HistoricalArchiveForQ13("qa-archive-one",profileId,now.plusSeconds(1))}.exceptionOrNull())
        assertNotNull(runCatching{g.bindInstalledAdapter("GFSettings").readQ14HistoricalArchiveForQ13("qa-archive-one",profileId,now)}.exceptionOrNull())
        assertNotNull(runCatching{q13.readQ14HistoricalArchive("qa-archive-one")}.exceptionOrNull())
        h.writableDatabase.execSQL("UPDATE v3_module_registry SET read_roles_json='[]' WHERE module_id='GFMealTimingService'")
        assertNotNull(runCatching{readHistory()}.exceptionOrNull())
        h.writableDatabase.execSQL("UPDATE v3_module_registry SET read_roles_json='[\\"research\\"]' WHERE module_id='GFMealTimingService'")
        h.writableDatabase.execSQL("UPDATE v3_module_registry SET feature_enabled=0 WHERE module_id='GFMealTimingService'")
        assertNotNull(runCatching{readHistory()}.exceptionOrNull())
        h.writableDatabase.execSQL("UPDATE v3_module_registry SET feature_enabled=1 WHERE module_id='GFMealTimingService'")
        assertEquals(a,readHistory())
        h.writableDatabase.execSQL("UPDATE v3_module_registry SET read_roles_json='[]' WHERE module_id='GFMealAbsorption'")
        assertNotNull(runCatching{readHistory()}.exceptionOrNull())
        h.writableDatabase.execSQL("UPDATE v3_module_registry SET read_roles_json='[\\"mealAbsorption\\"]' WHERE module_id='GFMealAbsorption'")
        val fingerprint=h.readableDatabase.rawQuery("SELECT fingerprint FROM v3_extended_receipts WHERE idempotency_key='qa-archive-key'",null).use{c->check(c.moveToFirst());c.getString(0)}
        h.writableDatabase.execSQL("UPDATE v3_extended_receipts SET fingerprint='qa-tampered' WHERE idempotency_key='qa-archive-key'")
        assertNotNull(runCatching{readHistory()}.exceptionOrNull())
        h.writableDatabase.execSQL("UPDATE v3_extended_receipts SET fingerprint=? WHERE idempotency_key='qa-archive-key'",arrayOf(fingerprint))
        assertEquals(a,readHistory());assertEquals(historyRev,s.revision())
'''
changes.append((p,s,replace_once(s,marker,marker+'\n'+extra.rstrip('\n'))))
for p,b,a in changes:
    p.write_text(a)
    print(p.name,hashlib.sha256(b.encode()).hexdigest(),hashlib.sha256(a.encode()).hexdigest())
