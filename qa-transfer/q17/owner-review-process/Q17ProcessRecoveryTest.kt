package org.glukopapa.v3.m00

import android.os.Process
import android.os.SystemClock
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.time.Instant

@RunWith(AndroidJUnit4::class)
class Q17ProcessRecoveryTest {
    private val ctx = InstrumentationRegistry.getInstrumentation().targetContext
    private val mode = InstrumentationRegistry.getArguments().getString("qaPhase").also {
        require(it == "pending" || it == "committed")
    }
    private val dir = File(ctx.noBackupFilesDir, "q17-process-test")
    private val state = File(dir, "state.json")
    private val helper = GfDbHelper(ctx)
    private fun asset(name: String) = ctx.assets.open("db/$name").bufferedReader().use { it.readText() }
    private val storage = GfV3Storage(helper, asset("module_catalog_v1.json"), asset("writer_grants_v0.12.json"))
    private val gateway = GfV3NativeModuleGateway(storage, GfV3NativeWriter(helper), GfV3CorrectionWriter(helper), helper)
    private val facts = GfV3Q07InjectionFacts(gateway.bindInstalledAdapter("GFInjectionFact"))
    private val review = GfV3Q07OwnerReview(helper, File(dir, "review"))
    private fun queue(dialog: (String, (Boolean) -> Unit) -> Unit) =
        GfV3Q07OwnerQueue(facts, storage, null, review, dialog)
    private fun request() = JSONObject().put("command", "confirm").put("profileId", "qa-process-fixture")
        .put("expectedRevision", storage.revision()).put("units", 0.5).put("site", "abdomen")
        .put("atUtc", Instant.now().minusSeconds(2).toString()).toString()
    private fun count(table: String) = helper.readableDatabase.rawQuery("SELECT COUNT(*) FROM $table", null).use {
        assertTrue(it.moveToFirst())
        it.getInt(0)
    }

    @Test fun seedAndWaitForForcedStop() {
        assertFalse(state.exists())
        helper.writableDatabase.execSQL("UPDATE v3_meta SET profile_id='qa-process-fixture',timezone='UTC' WHERE id=1")
        helper.writableDatabase.execSQL("""UPDATE v3_module_registry SET status='OWNER_INTEGRATION_ACCEPTED',
            feature_enabled=1,write_roles_json='["actionWriter"]' WHERE module_id='GFInjectionFact'""")
        val revision = storage.revision()
        val committed = mode == "committed"
        val q = queue { _, consent -> if (committed) consent(true) }
        val id = q.enqueue(request()).getString("ticket")
        if (committed) {
            val deadline = SystemClock.elapsedRealtime() + 10_000
            while (review.inspect().state != "CONFIRMED" && SystemClock.elapsedRealtime() < deadline) {
                SystemClock.sleep(20)
            }
        }
        val proof = review.inspect()
        if (committed) {
            assertEquals(id, proof.operation)
            assertEquals("CONFIRMED", proof.state)
        } else assertEquals("ACTIVE", proof.state)
        val stamp = JSONObject().put("id", id).put("pid", Process.myPid())
            .put("revision", revision).put("mode", mode).put("record", proof.record ?: JSONObject.NULL)
        val tmp = File(dir, "state.tmp")
        tmp.outputStream().use { it.write(stamp.toString().toByteArray(Charsets.UTF_8)); it.fd.sync() }
        assertTrue(tmp.renameTo(state))
        // Keep the writer, queue and instrumentation process alive for the host to terminate.
        SystemClock.sleep(90_000)
        fail("Host did not terminate the live process")
    }

    @Test fun verifyInReplacementProcess() {
        val prior = JSONObject(state.readText())
        assertNotEquals(prior.getInt("pid"), Process.myPid())
        assertEquals(mode, prior.getString("mode"))
        val id = prior.getString("id")
        val committed = mode == "committed"
        val proof = review.inspect()
        assertEquals(id, proof.operation)
        assertEquals(if (committed) "CONFIRMED" else "UNKNOWN", proof.state)
        if (committed) assertEquals(prior.getString("record"), proof.record)
        val revision = prior.getLong("revision")
        val expectedCount = if (committed) 1 else 0
        assertEquals(revision + expectedCount, storage.revision())
        var dialogs = 0
        queue { _, _ -> dialogs++ }.useQueue { q ->
            repeat(2) {
                val result = q.poll(id)
                assertEquals(if (committed) "FINISHED" else "UNKNOWN_OUTCOME", result.getString("state"))
                assertEquals(committed, result.getJSONObject("result").getBoolean("accepted"))
                if (committed) assertEquals(proof.record, result.getJSONObject("result").getString("recordId"))
                else assertFalse(result.getJSONObject("result").has("recordId"))
            }
            assertTrue(runCatching { q.enqueue(request()) }.isFailure)
        }
        assertEquals("Readback or unresolved reservation reached consent", 0, dialogs)
        assertEquals(expectedCount, count("v3_events"))
        assertEquals(expectedCount, count("v3_write_receipts"))
        assertEquals(revision + expectedCount, storage.revision())
        assertFalse(review.acknowledge(proof,false))
        assertTrue(review.acknowledge(proof,true))
        assertEquals("EMPTY",review.inspect().state)
        assertEquals(expectedCount,count("v3_events"))
        assertEquals(expectedCount,count("v3_write_receipts"))
        assertEquals(revision+1,storage.revision())
        assertEquals(if (committed) "FINISHED" else "UNKNOWN_OUTCOME",facts.readOperation(id).getString("state"))
        android.util.Log.i("Q17ProcessQA", "VERIFIED phase=$mode before=${prior.getInt("pid")} after=${Process.myPid()}")
        helper.close()
    }

    private inline fun GfV3Q07OwnerQueue.useQueue(block: (GfV3Q07OwnerQueue) -> Unit) {
        try { block(this) } finally { close() }
    }
}
