package org.glukopapa.v3.m00

import org.json.JSONObject

/** Disposable QA consumer of existing native metadata only. Not a production or WebView API. */
internal class Q17QaReadOnlyConsumer(private val storage: GfV3Storage) {
    private data class Context(val profile: String, val revision: Long, val input: Long, val epoch: Long) {
        companion object {
            fun of(j: JSONObject): Context {
                check(!j.isNull("profileId")) { "Q17_QA_PROFILE_REQUIRED" }
                return Context(j.getString("profileId"), j.getLong("revision"),
                    j.getLong("inputRevision"), j.getLong("restoreEpoch"))
            }
        }
    }

    /** Fresh authorized read every time, with no persisted cache, values or writer capability.
     * This is a point-in-time diagnostic; it cannot certify future freshness. */
    fun readSummary(): JSONObject {
        val before = Context.of(storage.readShellStamp())
        val result = GfV3Q13ConfirmedLinkHost.readCompleted(storage)
        check(result.getString("schema") == "GFStorage.Q13AssociationSnapshot.v1")
        check(result.getString("associationPolicy") == "EXPLICIT_VERIFIED_ONLY")
        check(!result.getBoolean("allowNumericAnalysis") && !result.getBoolean("allowWrite"))
        val stamp = result.getJSONObject("stamp")
        check(stamp.getBoolean("scanComplete"))
        val captured = Context.of(stamp)
        check(before == captured && captured == Context.of(storage.readShellStamp())) {
            "Q17_QA_CONTEXT_CHANGED"
        }
        return JSONObject().put("schema", "Q17.QA.MetadataSummary.v1")
            .put("verifiedAssociationCount", result.getJSONArray("associations").length())
            .put("unresolvedAssociationCount", result.getJSONArray("unresolvedAssociations").length())
            .put("coverage", result.getString("coverage"))
            .put("pointInTimeOnly", true).put("allowWrite", false).put("allowNumericAnalysis", false)
    }
}
