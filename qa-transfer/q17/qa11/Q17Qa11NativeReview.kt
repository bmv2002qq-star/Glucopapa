package org.glukopapa.v3.m00

import android.database.sqlite.SQLiteDatabase
import android.system.Os
import android.system.OsConstants
import java.io.File
import java.nio.ByteBuffer
import java.nio.channels.FileChannel
import java.nio.file.Files
import java.nio.file.LinkOption
import java.nio.file.Path
import java.nio.file.StandardCopyOption
import java.nio.file.StandardOpenOption
import java.security.MessageDigest
import org.json.JSONObject

/**
 * Android instrumentation only. Opaque operation metadata, no event writer, no WebView bridge.
 * All scope and proof values come from one native SQLite transaction and restore fence.
 * No automatic retry or medical payload persistence.
 */
internal class Q17Qa11NativeReview(private val helper: GfDbHelper, private val dir: File) {
    data class Review(val state: String, val operation: String? = null,
                      val epoch: Long = -1, val revision: Long = -1,
                      val record: String? = null, val version: Int = -1)
    private data class Marker(val scope: String, val id: String)
    private val writer = GfV3NativeWriter(helper)
    private val port = GfV3Q07ReceiptPort(helper,"GFInjectionFact",writer::moduleHasWriteRole)
    private val root: Path = dir.toPath()
    private val marker = root.resolve("marker")
    companion object {
        private val idPattern = Regex("q07-op-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
        private val digestPattern = Regex("[0-9a-f]{64}")
        private val locks = mutableMapOf<Path,Any>()
        private fun lockFor(path: Path) = synchronized(locks) { locks.getOrPut(path.toAbsolutePath().normalize()) { Any() } }
        private fun hash(s: String) = MessageDigest.getInstance("SHA-256").digest(s.toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it) }
    }
    private fun <T> inScope(block: (SQLiteDatabase,Long)->T): T = GfV3RestoreFence.capture {
        // Restore fence precedes DB and private file locks. Nested port reads use this same helper/transaction.
        val db = helper.readableDatabase
        db.beginTransactionNonExclusive()
        try {
            val epoch = GfV3RestoreFence.capture { Unit }.first
            block(db,epoch).also { db.setTransactionSuccessful() }
        } finally { db.endTransaction() }
    }.second
    private fun context(db: SQLiteDatabase): Pair<String,Long>? {
        if (!writer.moduleHasWriteRole(db,"GFInjectionFact","actionWriter")) return null
        return db.rawQuery("SELECT profile_id,revision FROM v3_meta WHERE id=1",null).use {
            if (!it.moveToFirst() || it.isNull(0) || it.getString(0).isBlank() || it.getLong(1)<0) null
            else hash("Q17-QA11|" + it.getString(0)) to it.getLong(1)
        }
    }
    private fun <T> locked(block: ()->T): T = synchronized(lockFor(root)) {
        Files.createDirectories(root)
        check(Files.isDirectory(root,LinkOption.NOFOLLOW_LINKS)) { "REVIEW_DIR_INVALID" }
        FileChannel.open(root.resolve("lock"),StandardOpenOption.CREATE,StandardOpenOption.WRITE,
            LinkOption.NOFOLLOW_LINKS).use { channel -> channel.lock().use { block() } }
    }
    private fun readMarker(): Marker? {
        if (Files.notExists(marker,LinkOption.NOFOLLOW_LINKS)) return null
        check(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS) && Files.size(marker)<=512) { "REVIEW_MARKER_INVALID" }
        val lines=Files.readAllLines(marker,Charsets.UTF_8)
        check(lines.size==3 && lines[0]=="1" && digestPattern.matches(lines[1]) && idPattern.matches(lines[2])) {
            "REVIEW_MARKER_INVALID"
        }
        return Marker(lines[1],lines[2])
    }
    private fun syncDir() {
        val fd=Os.open(dir.absolutePath,OsConstants.O_RDONLY or OsConstants.O_NOFOLLOW,0)
        try {
            check(OsConstants.S_ISDIR(Os.fstat(fd).st_mode)) { "REVIEW_DIR_INVALID" }
            Os.fsync(fd)
        } finally { Os.close(fd) }
    }
    /** Reserves metadata only. Does not execute the recorded operation. */
    fun reserve(id: String) = inScope { db,_ ->
        require(idPattern.matches(id))
        val c=checkNotNull(context(db)) { "REVIEW_SCOPE_UNAVAILABLE" }
        locked {
            check(readMarker()==null) { "REVIEW_UNRESOLVED" }
            val temp=Files.createTempFile(root,"marker-",".tmp")
            try {
                FileChannel.open(temp,StandardOpenOption.WRITE).use { channel ->
                    val bytes=ByteBuffer.wrap(("1\n"+c.first+"\n"+id+"\n").toByteArray(Charsets.UTF_8))
                    while(bytes.hasRemaining())channel.write(bytes)
                    channel.force(true)
                }
                Files.move(temp,marker,StandardCopyOption.ATOMIC_MOVE)
                syncDir()
            } finally { Files.deleteIfExists(temp) }
        }
    }
    private fun evaluate(db: SQLiteDatabase, epoch: Long): Review {
        val c=context(db) ?: return Review("UNAVAILABLE")
        val m=readMarker() ?: return Review("EMPTY")
        if(m.scope!=c.first)return Review("SCOPE_MISMATCH")
        val proof=port.lookup(m.id)
        if(proof.optString("state")!="FINISHED") return Review("UNKNOWN",m.id,epoch,c.second)
        val r=proof.getJSONObject("result")
        val v=r.getInt("recordVersion")
        val record=r.getString("recordId")
        if(!r.optBoolean("accepted") || r.optString("operationId")!=m.id ||
            r.optLong("revision",-1) !in 1..c.second || v<0 || !GfV3WriteContract.validId(record))
            return Review("UNKNOWN",m.id,epoch,c.second)
        return Review("CONFIRMED",m.id,epoch,c.second,record,v)
    }
    fun inspect(): Review = try { inScope { db,epoch -> locked { evaluate(db,epoch) } } }
        catch(_:Exception) { Review("UNAVAILABLE") }
    /** Require the exact reviewed native snapshot, not a browser-supplied boolean alone. */
    fun acknowledge(review: Review, ownerReviewed: Boolean): Boolean {
        if (!ownerReviewed || review.state!="CONFIRMED") return false
        return try {
            inScope { db,epoch -> locked {
                if(evaluate(db,epoch)!=review) false
                else { Files.delete(marker);syncDir();true }
            } }
        } catch(_:Exception) { false }
    }
}

/** Test-only consumer of Q13's real native scoped reader; no numeric result or inferred linkage. */
internal object Q17Qa11AssociationProjection {
    fun read(session: GfV3Storage.NativeYearSession, injectionId: String): JSONObject? {
        val link=GfV3Q13ConfirmedLinkHost(session).confirmedAssociation(injectionId) ?: return null
        val f=link.facts
        check(f.injectionId==injectionId)
        return JSONObject().put("linkId",link.id).put("profileId",link.profile)
            .put("injectionId",f.injectionId).put("injectionVersion",f.injectionVersion)
            .put("mealSessionId",f.mealSessionId).put("mealSessionVersion",f.mealSessionVersion)
            .put("mealEventId",f.mealEventId).put("mealEventVersion",f.mealEventVersion)
            .put("revision",link.revision)
    }
}
