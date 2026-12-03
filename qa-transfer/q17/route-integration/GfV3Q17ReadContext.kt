package org.glukopapa.v3.m00

import org.json.JSONObject
import java.security.MessageDigest

/**
 * Native read-side composition for the Q17 meal screen.
 * Draft and history are retrieved on separate demand-driven calls, never stored twice.
 * No JS registration, treatment calculation, writer, or automatic confirmation.
 */
internal class GfV3Q17ReadContext(
    private val storage: GfV3Storage,
    private val drafts: GfV3Q04NutritionDrafts
) {
    private data class Stamp(val profile: String, val rev: Long, val input: Long, val epoch: Long) {
        companion object {
            fun of(j: JSONObject): Stamp {
                check(!j.isNull("profileId")) { "Q17_PROFILE_REQUIRED" }
                return Stamp(j.getString("profileId"), j.getLong("revision"),
                    j.getLong("inputRevision"), j.getLong("restoreEpoch"))
            }
        }
        fun profileToken(): String = MessageDigest.getInstance("SHA-256")
            .digest(profile.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }
        fun matchesDraft(j: JSONObject): Boolean =
            j.getString("profileToken") == profileToken() &&
            j.getLong("revision") == rev && j.getString("restoreEpoch") == epoch.toString()
    }

    /** Current unverified Q04 draft; empty remains empty, no computed or invented items. */
    fun readDraft(): JSONObject {
        val before = Stamp.of(storage.readShellStamp())
        val draft = drafts.readPlateForQ17()
        check(before.matchesDraft(draft) && before == Stamp.of(storage.readShellStamp())) {
            "Q17_DRAFT_CONTEXT_CHANGED"
        }
        return draft
    }

    /** Current authorized Q13 association metadata, only on explicit native request.
     * A missing association is not evidence of a missing meal or injection. */
    fun readJournalAssociations(): JSONObject {
        val before = Stamp.of(storage.readShellStamp())
        val result = GfV3Q13ConfirmedLinkHost.readCompleted(storage)
        check(result.getString("schema") == "GFStorage.Q13AssociationSnapshot.v1" &&
            result.getString("associationPolicy") == "EXPLICIT_VERIFIED_ONLY" &&
            !result.getBoolean("allowNumericAnalysis") && !result.getBoolean("allowWrite"))
        check(Stamp.of(result.getJSONObject("stamp")) == before &&
            before == Stamp.of(storage.readShellStamp())) { "Q17_JOURNAL_CONTEXT_CHANGED" }
        return result
    }
}
