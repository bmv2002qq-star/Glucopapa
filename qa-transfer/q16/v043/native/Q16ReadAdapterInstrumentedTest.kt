package org.glukopapa.v3.m00

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.time.Instant
import java.time.temporal.ChronoUnit

/** Real native port acceptance candidate; isolated disposable profile and database. */
@RunWith(AndroidJUnit4::class)
class Q16ReadAdapterInstrumentedTest {
    @Test fun captureReadsScopedFactsWithoutWriting() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val database = "glukopapa_v3.db"
        val profile = "qa-q16-read-adapter"
        context.deleteDatabase(database)
        try {
            GfDbHelper(context).use { helper ->
                fun asset(name: String) = context.assets.open("db/$name").bufferedReader().use { it.readText() }
                val storage = GfV3Storage(helper, asset("module_catalog_v1.json"), asset("writer_grants_v0.12.json"))
                storage.initializeProfile(profile, "UTC", storage.revision())
                val gateway = GfV3NativeModuleGateway(storage, GfV3NativeWriter(helper), GfV3CorrectionWriter(helper), helper)
                val adapter = GfV3Q16ReadAdapter(gateway)
                val db = helper.writableDatabase
                val initialEnd = Instant.now().truncatedTo(ChronoUnit.MILLIS)
                assertTrue(runCatching { adapter.capture(initialEnd.minusSeconds(60), initialEnd) }.isFailure)
                db.execSQL("UPDATE v3_module_registry SET status='OWNER_INTEGRATION_ACCEPTED',feature_enabled=1,read_roles_json='[\"q16History\"]',write_roles_json='[]' WHERE module_id='GFCoefficients'")
                db.execSQL("UPDATE v3_module_registry SET status='OWNER_INTEGRATION_ACCEPTED',feature_enabled=1,read_roles_json='[\"journal\"]',write_roles_json='[\"actionWriter\"]' WHERE module_id='GFInjectionFact'")
                val injection = GfV3Q07InjectionFacts(gateway.bindInstalledAdapter("GFInjectionFact"))
                val older = Instant.now().minusSeconds(300).truncatedTo(ChronoUnit.MILLIS)
                val recent = Instant.now().minusSeconds(10).truncatedTo(ChronoUnit.MILLIS)
                injection.confirm("qa-read-old","qa-read-old-key",1.0,"abdomen",older.toString(),"",storage.revision(),true)
                injection.confirm("qa-read-new","qa-read-new-key",0.5,"abdomen",recent.toString(),"",storage.revision(),true)
                val end = Instant.now().truncatedTo(ChronoUnit.MILLIS)
                val start = recent.minusSeconds(1)
                val baseline = storage.revision()
                fun count(table:String):Long = db.rawQuery("SELECT COUNT(*) FROM "+table,null).use { c -> check(c.moveToFirst()); c.getLong(0) }
                val eventsBefore = count("v3_events")
                val coefficientsBefore = count("v3_coefficients")
                val proposalsBefore = count("v3_coefficient_proposals")
                val result = adapter.capture(start,end)
                val done = JSONObject(result.completionJson)
                assertEquals(profile,done.getString("profileId"))
                assertEquals(baseline,done.getLong("revision"))
                assertEquals(end,result.asOf)
                assertEquals(start,result.analysisStart)
                assertTrue(done.getBoolean("scanComplete"))
                assertEquals("NOT_PROVEN",done.getString("coverage"))
                val staged = result.facts.filter { it.domain=="events" }
                assertEquals(1,staged.size)
                assertEquals("qa-read-new",JSONObject(staged.single().rawRowJson).getString("historyRecordId"))
                assertEquals("qa-read-new",JSONObject(staged.single().rawProofJson).getString("recordId"))
                // Exercise the normalizer on facts obtained from the actual native port.
                val normalized = GfV3Q16EvidenceInput.normalize(result)
                assertEquals(profile,normalized.getString("profileId"))
                assertEquals(done.getString("sessionId"),normalized.getString("sessionId"))
                assertEquals(baseline,normalized.getLong("revision"))
                assertEquals(start,Instant.parse(normalized.getString("fromIso")))
                assertEquals(end,Instant.parse(normalized.getString("asOfIso")))
                val rapid = normalized.getJSONArray("verifiedRapidFacts")
                assertEquals(1,rapid.length())
                val actual = rapid.getJSONObject(0)
                assertEquals("qa-read-new",actual.getString("id"))
                assertEquals(0.5,actual.getDouble("units"),0.0)
                assertEquals("UNKNOWN",actual.getString("purpose"))
                assertEquals("UNKNOWN",actual.getString("mealAssociation"))
                assertEquals(0,normalized.getJSONArray("meals").length())
                assertEquals(0,normalized.getJSONArray("corrections").length())
                assertEquals("NOT_PROVEN",normalized.getString("dailyCoverage"))
                assertFalse(normalized.getBoolean("allowDose"))
                assertFalse(normalized.getBoolean("autoApply"))
                val calculated = Q16JsChainHarness.evaluate(done,normalized)
                assertEquals("RECORDED_ROWS_VERIFIED",calculated.getString("technicalStatus"))
                assertEquals("TECHNICAL_OBSERVATIONS_ONLY",calculated.getString("outputScope"))
                assertEquals("OBSERVATIONS_ONLY",calculated.getJSONObject("history").getString("status"))
                assertEquals(8,calculated.getJSONObject("history").getJSONArray("summary").length())
                assertTrue(calculated.isNull("initial"))
                assertTrue(calculated.isNull("estimate"))
                assertFalse(calculated.getBoolean("allowDose"))
                assertFalse(calculated.getBoolean("autoApply"))
                // A changed payload cannot retain the old native row digest.
                val changedRow = JSONObject(staged.single().rawRowJson).put("qaTampered",true)
                val changed = staged.single().copy(rawRowJson=changedRow.toString())
                val altered = result.copy(facts=result.facts.map { if (it==staged.single()) changed else it })
                val failure = runCatching { GfV3Q16EvidenceInput.normalize(altered) }.exceptionOrNull()
                assertEquals("Q16_NORMALIZATION_ROW_BINDING",failure?.message)
                val repeated = result.copy(facts=result.facts+staged.single())
                val duplicate = runCatching { GfV3Q16EvidenceInput.normalize(repeated) }.exceptionOrNull()
                assertEquals("Q16_NORMALIZATION_DUPLICATE_FACT",duplicate?.message)
                assertEquals(baseline,storage.revision())
                assertEquals(eventsBefore,count("v3_events"))
                assertEquals(coefficientsBefore,count("v3_coefficients"))
                assertEquals(proposalsBefore,count("v3_coefficient_proposals"))
                assertFalse(done.getBoolean("allowWrite"))
                assertFalse(done.getBoolean("allowDose"))
            }
        } finally {
            context.deleteDatabase(database)
        }
    }
}
