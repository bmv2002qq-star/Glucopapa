package org.glukopapa.v3.m00

import android.content.ContentValues
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.time.Instant

/** Disposable synthetic storage fixture, not a native clinical publisher. */
@RunWith(AndroidJUnit4::class)
class Q14Schema15ResearchRestoreInstrumentedTest {
    private val ctx get()=InstrumentationRegistry.getInstrumentation().targetContext
    private val dbName="glukopapa_v3.db"
    private val owner="GFMealAbsorption"
    private val profile="qa-q14-v030"

    @Test fun q14HistoricalNumericRowsSurviveEncryptedRestoreWithoutBecomingCurrent() {
        ctx.deleteDatabase(dbName)
        val h=GfDbHelper(ctx)
        try {
            fun asset(n:String)=ctx.assets.open("db/$n").bufferedReader().use{it.readText()}
            val s=GfV3Storage(h,asset("module_catalog_v1.json"),asset("writer_grants_v0.12.json"))
            s.initializeProfile(profile,"UTC",s.revision())
            val g=GfV3NativeModuleGateway(s,GfV3NativeWriter(h),GfV3CorrectionWriter(h),h)
            val db=h.writableDatabase
            assertEquals(15,db.version)
            fun count(sql:String)=db.rawQuery(sql,null).use{check(it.moveToFirst());it.getLong(0)}
            fun rows(table:String):List<List<String?>> = db.rawQuery("SELECT * FROM $table ORDER BY rowid",null).use { c ->
                val r=mutableListOf<List<String?>>()
                while(c.moveToNext()) r.add((0 until c.columnCount).map { if(c.isNull(it)) null else c.getString(it) })
                // Physical row order is not part of the restore contract.
                r.sortedBy { JSONObject().put("row",org.json.JSONArray(it)).toString() }
            }
            val initialGrants=rows("v3_write_grants")
            assertEquals(0L,count("SELECT COUNT(*) FROM v3_write_grants WHERE role='cobPublisher'"))
            db.execSQL("UPDATE v3_module_registry SET status='OWNER_INTEGRATION_ACCEPTED',feature_enabled=1,read_roles_json='[\"settings\"]',write_roles_json='[\"settingsWriter\"]' WHERE module_id='GFSettings'")
            g.bindInstalledAdapter("GFSettings").append("settingsWriter","qa-v030-model",s.revision(),JSONObject().put("settingChangeId","qa-v030-model-row").put("settingKey","foodModel").put("value",JSONObject().put("selectedModel","GFForecast").put("source","OWNER_MANUAL")).put("effectiveAtUtc",Instant.now().toString()))
            val inputRev=count("SELECT input_revision FROM v3_meta WHERE id=1")
            val settingsRev=count("SELECT updated_revision FROM v3_profile_settings WHERE profile_id='qa-q14-v030' AND setting_key='foodModel'")
            // Temporary permissions in this disposable test only.
            db.execSQL("UPDATE v3_module_registry SET status='OWNER_INTEGRATION_ACCEPTED',feature_enabled=1,read_roles_json='[\"mealAbsorption\"]',write_roles_json='[\"cobPublisher\"]' WHERE module_id=?",arrayOf(owner))
            db.execSQL("INSERT INTO v3_write_grants VALUES(?, 'cobPublisher','OWNER_GRANTED_EXPERIMENTAL','PREPARED_NATIVE','OWNER_EXPLICIT_REQUEST_20261121')",arrayOf(owner))
            val port=g.bindInstalledAdapter(owner)
            val d=port.prepareQ14Diagnostic("qa-v030-diagnostic","qa-v030-diagnostic-key")
            val read=checkNotNull(port.publishQ14Diagnostic(d))
            val diagRev=s.revision()
            assertTrue(read().isNull("cob"))
            fun fixture(id:String,model:String,cob:Double,absorbed:Double) {
                val current=s.revision();val next=Math.addExact(current,1L);val now=Instant.now().toString()
                val json=JSONObject().put("fixtureOnly",true).put("id",id).toString()
                val sha=java.security.MessageDigest.getInstance("SHA-256").digest(json.toByteArray(Charsets.UTF_8)).joinToString(""){"%02x".format(it.toInt() and 255)}
                db.beginTransaction()
                try {
                    db.insertOrThrow("v3_meal_absorption",null,ContentValues().apply {
                        put("publication_id",id);put("profile_id",profile);put("model_id",model);put("model_version","fixture-only")
                        put("source_revision",inputRev);put("computed_at_utc",now);put("input_digest",sha)
                        put("result_status","RESEARCH_CALCULATED");put("reason_code","EXPERIMENTAL_MODEL_OUTPUT");put("cob_g",cob)
                        put("created_revision",next);put("source_module",owner);put("result_scope","HISTORICAL_RESEARCH_ONLY");put("allow_dose",0)
                        put("input_revision",inputRev);put("settings_revision",settingsRev);put("restore_epoch",GfV3RestoreFence.capture{Unit}.first)
                        put("permission_generation",count("SELECT generation FROM v3_q14_permission_generation WHERE id=1"));put("as_of_utc",now)
                        put("parameter_version","fixture-only");put("total_carbs_g",3.0);put("absorbed_carbs_g",absorbed);put("evidence_json",json)
                    })
                    db.execSQL("INSERT INTO v3_extended_receipts VALUES(?,?,'mealAbsorption',?,?,?,?)",arrayOf(id+"-key",profile,id,sha,next,owner))
                    db.execSQL("INSERT INTO v3_extended_change_feed VALUES(?,'mealAbsorption',?,?,?)",arrayOf(next,id,now,owner))
                    db.execSQL("INSERT INTO v3_audit VALUES(?,'mealAbsorption',?,'QA_FIXTURE',?,?)",arrayOf(next,id,owner,now))
                    assertEquals(1,db.update("v3_meta",ContentValues().apply{put("revision",next)},"id=1 AND revision=?",arrayOf(current.toString())))
                    db.setTransactionSuccessful()
                } finally {db.endTransaction()}
            }
            fixture("qa-v030-history-positive","GFForecast",2.0,1.0)
            fixture("qa-v030-history-zero","GFCOB",0.0,3.0)
            assertEquals(diagRev+2,s.revision())
            assertEquals(inputRev,count("SELECT input_revision FROM v3_meta WHERE id=1"))
            assertEquals(2L,count("SELECT COUNT(*) FROM v3_meal_absorption WHERE result_scope='HISTORICAL_RESEARCH_ONLY' AND cob_g IS NOT NULL AND allow_dose=0"))
            assertTrue(read().isNull("cob"));assertFalse(read().getBoolean("allowDose"))
            val tables=listOf("v3_meal_absorption","v3_extended_receipts","v3_extended_change_feed","v3_audit","v3_meta","v3_write_grants")
            val before=tables.associateWith(::rows)
            val revision=s.revision();val generation=count("SELECT generation FROM v3_q14_permission_generation WHERE id=1")
            val backup=GfV3EncryptedSnapshot(ctx,h);val pass="qa-v030-synthetic-only".toCharArray();val enc=backup.createEncrypted(pass)
            try {
                assertEquals(15,backup.inspectEncrypted(enc,pass).dbVersion)
                db.execSQL("DELETE FROM v3_meal_absorption WHERE result_scope='HISTORICAL_RESEARCH_ONLY'")
                assertEquals(0L,count("SELECT COUNT(*) FROM v3_meal_absorption WHERE result_scope='HISTORICAL_RESEARCH_ONLY'"))
                backup.restoreEncrypted(enc,pass,revision)
                for(t in tables)assertEquals(t,before[t],rows(t))
                assertTrue(count("SELECT generation FROM v3_q14_permission_generation WHERE id=1")>generation)
                assertNotNull(runCatching{read()}.exceptionOrNull())
                val afterPort=g.bindInstalledAdapter(owner)
                val fresh=checkNotNull(afterPort.publishQ14Diagnostic(afterPort.prepareQ14Diagnostic("qa-v030-after","qa-v030-after-key")))
                assertTrue(fresh().isNull("cob"));assertFalse(fresh().getBoolean("allowDose"))
                assertEquals(1L,count("SELECT COUNT(*) FROM v3_meal_absorption WHERE publication_id='qa-v030-history-zero' AND cob_g=0 AND result_scope='HISTORICAL_RESEARCH_ONLY'"))
                assertEquals(1L,count("SELECT COUNT(*) FROM v3_meal_absorption WHERE publication_id='qa-v030-history-positive' AND cob_g=2 AND result_scope='HISTORICAL_RESEARCH_ONLY'"))
                assertEquals(initialGrants.size+1,rows("v3_write_grants").size)
            } finally {enc.fill(0);pass.fill('\u0000')}
        } finally {h.close();ctx.deleteDatabase(dbName)}
    }
}
