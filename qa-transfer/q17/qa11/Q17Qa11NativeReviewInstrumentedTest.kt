package org.glukopapa.v3.m00

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import java.io.File
import java.time.Instant
import java.util.UUID
import java.util.concurrent.Executors
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** Disposable emulator fixtures only. Never install on a device holding real data. */
@RunWith(AndroidJUnit4::class)
class Q17Qa11NativeReviewInstrumentedTest {
    private val ctx get() = InstrumentationRegistry.getInstrumentation().targetContext
    private lateinit var helper: GfDbHelper
    private lateinit var storage: GfV3Storage
    private lateinit var facts: GfV3Q07InjectionFacts
    private lateinit var dir: File
    private val profile="qa11-review-fixture"
    @Before fun prepare() {
        ctx.deleteDatabase("glukopapa_v3.db")
        dir=File(ctx.noBackupFilesDir,"q17-review-test-"+UUID.randomUUID())
        open()
        helper.writableDatabase.execSQL("UPDATE v3_meta SET profile_id=?,timezone='UTC' WHERE id=1",arrayOf(profile))
        helper.writableDatabase.execSQL("""UPDATE v3_module_registry SET status='OWNER_INTEGRATION_ACCEPTED',
            feature_enabled=1,write_roles_json='["actionWriter"]' WHERE module_id='GFInjectionFact'""")
    }
    @After fun cleanup() {
        if (::helper.isInitialized) helper.close()
        if (::dir.isInitialized) dir.deleteRecursively()
        ctx.deleteDatabase("glukopapa_v3.db")
    }
    private fun open() {
        helper=GfDbHelper(ctx)
        fun asset(name:String)=ctx.assets.open("db/$name").bufferedReader().use{it.readText()}
        storage=GfV3Storage(helper,asset("module_catalog_v1.json"),asset("writer_grants_v0.12.json"))
        val g=GfV3NativeModuleGateway(storage,GfV3NativeWriter(helper),GfV3CorrectionWriter(helper),helper)
        facts=GfV3Q07InjectionFacts(g.bindInstalledAdapter("GFInjectionFact"))
    }
    private fun review()=Q17Qa11NativeReview(helper,dir)
    private fun newId()=GfV3Q07ReceiptPort.newOperationId()
    private fun fixture(id:String) {
        facts.confirm("qa11-fixture-record",id,0.5,"abdomen",Instant.now().minusSeconds(10).toString(),"",storage.revision(),true)
    }
    private fun count()=helper.readableDatabase.rawQuery("SELECT COUNT(*) FROM v3_events",null).use{it.moveToFirst();it.getInt(0)}
    @Test fun markerReopenReadsNativeProofWithoutEventMutation() {
        val id=newId();review().reserve(id);fixture(id)
        val revision=storage.revision()
        helper.close();open()
        val r=review();val proof=r.inspect()
        assertEquals("CONFIRMED",proof.state);assertEquals(id,proof.operation)
        assertEquals("qa11-fixture-record",proof.record)
        assertFalse(r.acknowledge(proof,false))
        assertTrue(r.acknowledge(proof,true))
        assertEquals("EMPTY",r.inspect().state)
        assertEquals(revision,storage.revision());assertEquals(1,count())
    }
    @Test fun unknownMarkerIsNotClearedOrReplayed() {
        val id=newId();review().reserve(id)
        val revision=storage.revision();val r=review()
        val unknown=r.inspect()
        assertEquals("UNKNOWN",unknown.state);assertEquals(id,unknown.operation)
        assertFalse(r.acknowledge(unknown,true))
        assertTrue(runCatching{r.reserve(newId())}.isFailure)
        assertEquals(unknown,r.inspect());assertEquals(0,count());assertEquals(revision,storage.revision())
    }
    @Test fun backupBeforeProofKeepsMetadataAndUnknownState() {
        val backup=GfV3EncryptedSnapshot(ctx,helper);val pass="qa11-fixture-only".toCharArray()
        val data=backup.createEncrypted(pass)
        try {
            val id=newId();val r=review();r.reserve(id);fixture(id)
            val proof=r.inspect();assertEquals("CONFIRMED",proof.state)
            backup.restoreEncrypted(data,pass,storage.revision())
            assertFalse(r.acknowledge(proof,true));assertEquals("UNKNOWN",r.inspect().state)
            assertEquals(id,r.inspect().operation);assertEquals(0,count())
        } finally { data.fill(0);pass.fill(' ') }
    }
    @Test fun backupAfterProofInvalidatesOldReviewEvenWithSameReceipt() {
        val id=newId();val r=review();r.reserve(id);fixture(id)
        val proof=r.inspect();assertEquals("CONFIRMED",proof.state)
        val backup=GfV3EncryptedSnapshot(ctx,helper);val pass="qa11-fixture-only".toCharArray()
        val data=backup.createEncrypted(pass)
        try {
            backup.restoreEncrypted(data,pass,storage.revision())
            assertFalse(r.acknowledge(proof,true))
            val current=r.inspect();assertEquals("CONFIRMED",current.state)
            assertNotEquals(proof.epoch,current.epoch)
            assertTrue(r.acknowledge(current,true));assertEquals(1,count())
        } finally { data.fill(0);pass.fill(' ') }
    }
    @Test fun changedProfileCannotExposeOrClearMarker() {
        val id=newId();val r=review();r.reserve(id);fixture(id)
        val old=r.inspect();assertEquals("CONFIRMED",old.state)
        helper.writableDatabase.execSQL("UPDATE v3_meta SET profile_id='qa11-other-profile' WHERE id=1")
        assertEquals("SCOPE_MISMATCH",r.inspect().state);assertNull(r.inspect().operation)
        assertFalse(r.acknowledge(old,true))
        helper.writableDatabase.execSQL("UPDATE v3_meta SET profile_id=? WHERE id=1",arrayOf(profile))
        assertEquals("CONFIRMED",r.inspect().state);assertEquals(1,count())
    }
    @Test fun revokedOwnerCannotExposeOrClearMarker() {
        val id=newId();val r=review();r.reserve(id);fixture(id)
        val old=r.inspect();assertEquals("CONFIRMED",old.state)
        helper.writableDatabase.execSQL("UPDATE v3_module_registry SET feature_enabled=0 WHERE module_id='GFInjectionFact'")
        assertEquals("UNAVAILABLE",r.inspect().state);assertNull(r.inspect().operation)
        assertFalse(r.acknowledge(old,true))
        helper.writableDatabase.execSQL("UPDATE v3_module_registry SET feature_enabled=1 WHERE module_id='GFInjectionFact'")
        assertEquals("CONFIRMED",r.inspect().state);assertEquals(1,count())
    }
    @Test fun revisedSnapshotNeedsNewExplicitReview() {
        val id=newId();val r=review();r.reserve(id);fixture(id)
        val old=r.inspect();assertEquals("CONFIRMED",old.state)
        facts.correct("qa11-fixture-record","qa11-fixture-correction",newId(),storage.revision(),0,
            1.0,"arm","Synthetic QA correction",true)
        assertFalse(r.acknowledge(old,true))
        val fresh=r.inspect();assertEquals("CONFIRMED",fresh.state)
        assertTrue(fresh.revision>old.revision);assertEquals(0,fresh.version)
        assertTrue(r.acknowledge(fresh,true));assertEquals(1,count())
    }
    @Test fun markerContainsOnlyVersionDigestAndOpaqueIdentifier() {
        val id=newId();review().reserve(id);fixture(id)
        val file=File(dir,"marker")
        assertTrue(dir.canonicalPath.startsWith(ctx.noBackupFilesDir.canonicalPath+File.separator))
        val lines=file.readLines()
        assertEquals(3,lines.size);assertEquals("1",lines[0]);assertTrue(lines[1].matches(Regex("[0-9a-f]{64}")))
        assertEquals(id,lines[2]);assertFalse(file.readText().contains(profile))
        assertFalse(file.readText().contains("qa11-fixture-record"))
    }
    @Test fun corruptMarkerFailsClosed() {
        val r=review();r.reserve(newId())
        File(dir,"marker").writeText("invalid")
        assertEquals("UNAVAILABLE",r.inspect().state)
        assertTrue(runCatching{r.reserve(newId())}.isFailure)
        assertEquals(0,count())
    }
    @Test fun competingReservationsDoNotReplaceFirstMarker() {
        val pool=Executors.newFixedThreadPool(4)
        try {
            val ids=(1..8).map{newId()}
            val outcomes=ids.map{id->pool.submit<Boolean>{runCatching{review().reserve(id)}.isSuccess}}.map{it.get()}
            assertEquals(1,outcomes.count{it});assertEquals(ids[outcomes.indexOf(true)],review().inspect().operation)
            assertEquals(0,count())
        } finally { pool.shutdownNow() }
    }
}
