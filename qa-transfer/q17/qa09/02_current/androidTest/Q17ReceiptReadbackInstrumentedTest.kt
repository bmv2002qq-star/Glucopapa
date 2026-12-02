package org.glukopapa.v3.m00

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.json.JSONObject

/** Disposable Android QA only. Synthetic fixture; never install in production. */
@RunWith(AndroidJUnit4::class)
class Q17ReceiptReadbackInstrumentedTest {
    private val ctx get() = InstrumentationRegistry.getInstrumentation().targetContext
    private lateinit var helper:GfDbHelper
    private lateinit var storage:GfV3Storage
    private lateinit var gateway:GfV3NativeModuleGateway
    private lateinit var facts:GfV3Q07InjectionFacts
    private val whenUtc="2026-11-24T10:30:00Z"
    @Before fun before() {
        InstrumentationRegistry.getInstrumentation().waitForIdleSync()
        ctx.deleteDatabase("glukopapa_v3.db")
        helper=GfDbHelper(ctx)
        storage=GfV3Storage(helper,
            ctx.assets.open("db/module_catalog_v1.json").bufferedReader().use { it.readText() },
            ctx.assets.open("db/writer_grants_v0.12.json").bufferedReader().use { it.readText() })
        gateway=GfV3NativeModuleGateway(storage,GfV3NativeWriter(helper),GfV3CorrectionWriter(helper),helper)
        facts=GfV3Q07InjectionFacts(gateway.bindInstalledAdapter("GFInjectionFact"))
        helper.writableDatabase.execSQL("UPDATE v3_meta SET profile_id='q07-qa-child',timezone='Europe/Warsaw' WHERE id=1")
    }
    @After fun after() {helper.close();ctx.deleteDatabase("glukopapa_v3.db")}
    private fun rev()=storage.revision()
    private fun acceptOwner() {
        helper.writableDatabase.execSQL("UPDATE v3_module_registry SET status='OWNER_INTEGRATION_ACCEPTED',feature_enabled=1,write_roles_json='[\"actionWriter\"]',read_roles_json='[\"journal\"]' WHERE module_id='GFInjectionFact'")
    }
    private fun rows(table:String):Long=helper.readableDatabase.rawQuery("SELECT COUNT(*) FROM $table",null).use { c ->
        assertTrue(c.moveToFirst());c.getLong(0)
    }
    private fun confirm(id:String="q07-inj-native-1",key:String="q07-write-native-1",dose:Double=1.0,
                        expectedRevision:Long=rev(),confirmed:Boolean=true):JSONObject =
        facts.confirm(id,key,dose,"abdomen",whenUtc,"",expectedRevision,confirmed)
    private fun reject(body:()->Unit) {
        try { body();fail("Q07 SHOULD HAVE REJECTED THE OPERATION") }
        catch(e:IllegalArgumentException) {} catch(e:SecurityException) {} catch(e:IllegalStateException) {}
    }
    @Test fun stableNativeKeyReturnsExistingReceiptWithoutNewFact() {
        acceptOwner(); val before=rev(); val first=confirm(expectedRevision=before)
        val second=confirm(expectedRevision=before)
        assertTrue(first.getBoolean("created")); assertFalse(second.getBoolean("created"))
        assertEquals(first.getString("recordId"),second.getString("recordId"))
        assertEquals(first.getLong("revision"),second.getLong("revision"))
        assertEquals(1L,rows("v3_events")); assertEquals(1L,rows("v3_write_receipts"))
        assertEquals(before+1,rev())
    }
    @Test fun changedPayloadUnderSameKeyFails() {
        acceptOwner(); confirm(); val current=rev()
        reject { confirm(dose=1.5) }
        assertEquals(current,rev()); assertEquals(1L,rows("v3_events")); assertEquals(1L,rows("v3_write_receipts"))
    }
    @Test fun revokedOwnerCannotReplayKnownKey() {
        acceptOwner(); confirm(); val current=rev()
        helper.writableDatabase.execSQL("UPDATE v3_module_registry SET feature_enabled=0 WHERE module_id='GFInjectionFact'")
        reject { confirm() }
        assertEquals(current,rev()); assertEquals(1L,rows("v3_events")); assertEquals(1L,rows("v3_write_receipts"))
    }
    @Test fun receiptMatchesStoredFactInSameSnapshot() {
        acceptOwner(); val output=confirm()
        helper.readableDatabase.rawQuery("SELECT r.profile_id,r.source_module,r.domain,r.record_id,r.revision,e.profile_id,e.source_module,e.event_id,e.created_revision FROM v3_write_receipts r JOIN v3_events e ON r.idempotency_key=e.idempotency_key WHERE r.idempotency_key=?",arrayOf("q07-write-native-1")).use { c ->
            assertTrue(c.moveToFirst()); assertEquals("q07-qa-child",c.getString(0)); assertEquals("GFInjectionFact",c.getString(1)); assertEquals("events",c.getString(2)); assertEquals(output.getString("recordId"),c.getString(3)); assertEquals(output.getLong("revision"),c.getLong(4)); assertEquals(c.getString(0),c.getString(5)); assertEquals(c.getString(1),c.getString(6)); assertEquals(c.getString(3),c.getString(7)); assertEquals(c.getLong(4),c.getLong(8)); assertFalse(c.moveToNext())
        }
    }
    @Test fun backupBeforeFactRemovesEvidenceButDoesNotAuthorizeReplay() {
        acceptOwner(); val pass="q17-qa-only-secret".toCharArray(); val snapshot=GfV3EncryptedSnapshot(ctx,helper)
        val encrypted=snapshot.createEncrypted(pass)
        try {
            confirm(); assertEquals(1L,rows("v3_events")); assertEquals(1L,rows("v3_write_receipts"))
            val (epoch,_)=GfV3RestoreFence.capture { rev() }
            snapshot.restoreEncrypted(encrypted,pass,rev())
            assertEquals(0L,rows("v3_events")); assertEquals(0L,rows("v3_write_receipts"))
            assertTrue(GfV3RestoreFence.ifCurrent(epoch,{true},{false}))
            // No new confirm call. Absence of evidence cannot establish absence of the actual action.
        } finally { encrypted.fill(0); pass.fill(' ') }
    }
    @Test fun backupAfterFactRetainsMatchingReceipt() {
        acceptOwner(); val first=confirm(); val pass="q17-qa-only-secret".toCharArray(); val snapshot=GfV3EncryptedSnapshot(ctx,helper)
        val encrypted=snapshot.createEncrypted(pass)
        try {
            confirm(id="q17-qa-second",key="q17-qa-key-second"); assertEquals(2L,rows("v3_events"))
            snapshot.restoreEncrypted(encrypted,pass,rev())
            assertEquals(1L,rows("v3_events")); assertEquals(1L,rows("v3_write_receipts"))
            helper.readableDatabase.rawQuery("SELECT record_id FROM v3_write_receipts WHERE idempotency_key=?",arrayOf("q07-write-native-1")).use { c -> assertTrue(c.moveToFirst());assertEquals(first.getString("recordId"),c.getString(0));assertFalse(c.moveToNext()) }
        } finally { encrypted.fill(0); pass.fill(' ') }
    }
}
