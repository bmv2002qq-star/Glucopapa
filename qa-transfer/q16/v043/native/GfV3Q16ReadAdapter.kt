package org.glukopapa.v3.m00

import java.time.Instant
import java.time.temporal.ChronoUnit
import org.json.JSONObject

/**
 * Q16 owner-only read adapter for the existing GFStorage native port.
 * No direct SQL, no additional permissions, no persistence, no JS/UI bridge.
 * This capture exposes exact staged evidence to the internal Q16 normalizer.
 * Traversal success alone does not establish clinical coverage or meal/bolus association.
 */
internal class GfV3Q16ReadAdapter(gateway: GfV3NativeModuleGateway) {
    private val port = gateway.bindInstalledAdapter(GfV3Q16HistoryPolicy.OWNER)

    internal data class StagedFact(
        val domain: String,
        val pageIndex: Long,
        val rawRowJson: String,
        val rawProofJson: String
    )

    internal data class Capture(
        val completionJson: String,
        val analysisStart: Instant,
        val asOf: Instant,
        val facts: List<StagedFact>,
        val unplacedByDomain: Map<String, Long>
    )

    // Technical resource limits only; not thresholds for physiological selection.
    private companion object {
        const val PAGE_SIZE = 20
        const val MAX_RETAINED_CHARS = 16_000_000L
        const val MAX_RETAINED_FACTS = 100_000
    }

    internal fun capture(analysisStart: Instant, requestedAsOf: Instant): Capture {
        val asOf = requestedAsOf.truncatedTo(ChronoUnit.MILLIS)
        require(analysisStart < asOf && analysisStart == analysisStart.truncatedTo(ChronoUnit.MILLIS)) {
            "Q16_ANALYSIS_PERIOD_INVALID"
        }
        val session = port.openQ16History(asOf)
        try {
            val facts = ArrayList<StagedFact>()
            val unplaced = linkedMapOf<String, Long>()
            var retainedChars = 0L
            var stamp: List<Any>? = null
            fun context(p: JSONObject): List<Any> = listOf(
                p.getString("sessionId"), p.getString("profileId"), p.getLong("revision"),
                p.getLong("inputRevision"), p.getLong("restoreEpoch"),
                p.getString("timeZone"), p.getLong("q16PermissionGeneration"),
                p.getString("fromUtc"), p.getString("throughUtc")
            )
            for (domain in GfV3Q16HistoryPolicy.domains.sorted()) {
                var pages = 0L
                var more: Boolean
                var missing = 0L
                do {
                    val page = session.read(domain, PAGE_SIZE)
                    val current = context(page)
                    if (stamp == null) stamp = current
                    check(stamp == current &&
                        page.getString("schema") == "GFStorage.YearHistory.v1" &&
                        page.getString("domain") == domain &&
                        page.getLong("pageIndex") == ++pages &&
                        page.getBoolean("sessionStaged") &&
                        !page.getBoolean("allowDose") && !page.getBoolean("allowWrite")) {
                        "Q16_NATIVE_PAGE_CONTEXT_MISMATCH"
                    }
                    val rows = page.getJSONArray("rows")
                    val evidence = page.getJSONObject("q16SourceEvidence")
                    val proofs = evidence.getJSONArray("rowEvidence")
                    val unstamped = page.getJSONArray("unplacedRows").length()
                    check(evidence.getString("domain") == domain &&
                        evidence.getInt("placed") == rows.length() &&
                        evidence.getInt("unplaced") == unstamped &&
                        proofs.length() == rows.length()) { "Q16_NATIVE_EVIDENCE_MISMATCH" }
                    missing = Math.addExact(missing, unstamped.toLong())
                    for (i in 0 until rows.length()) {
                        val row = rows.getJSONObject(i)
                        val proof = proofs.getJSONObject(i)
                        check(proof.getInt("rowIndex") == i &&
                            row.getString("historyRecordId") == proof.getString("recordId")) {
                            "Q16_NATIVE_EVIDENCE_ID_MISMATCH"
                        }
                        val time = Instant.ofEpochSecond(row.getLong("historyEpochSecond"), row.getLong("historyNano"))
                        // Retain all condition and setting rows from the source period for context.
                        // For food/CGM/event rows use the requested analysis range.
                        if (domain != "conditionPeriods" && domain != "settingHistory" &&
                            (time < analysisStart || time > asOf)) continue
                        val raw = row.toString()
                        val proofRaw = proof.toString()
                        retainedChars = Math.addExact(retainedChars, raw.length.toLong() + proofRaw.length)
                        check(retainedChars <= MAX_RETAINED_CHARS && facts.size < MAX_RETAINED_FACTS) {
                            "Q16_CAPTURE_RESOURCE_LIMIT"
                        }
                        facts.add(StagedFact(domain, pages, raw, proofRaw))
                    }
                    more = page.getBoolean("hasMore")
                } while (more)
                unplaced[domain] = missing
            }
            val done = session.finish()
            check(context(done) == stamp &&
                done.getString("schema") == "GFStorage.YearSession.v1" &&
                done.getString("moduleId") == GfV3Q16HistoryPolicy.OWNER &&
                done.getBoolean("scanComplete") &&
                done.getString("coverage") == "NOT_PROVEN" &&
                Instant.parse(done.getString("throughUtc")) == asOf &&
                analysisStart >= Instant.parse(done.getString("fromUtc")) &&
                !done.getBoolean("allowDose") && !done.getBoolean("allowWrite") &&
                !done.getBoolean("autoApply")) { "Q16_NATIVE_COMPLETION_MISMATCH" }
            val scope = done.getJSONObject("q16ScopedCoverage")
            check(scope.getString("status") == "SCOPED_RECORDED_ROWS_VERIFIED" &&
                scope.getString("scope") == "RECORDED_SQLITE_SNAPSHOT_ONLY") {
                "Q16_NATIVE_SCOPE_NOT_VERIFIED"
            }
            for ((domain, n) in unplaced) {
                check(scope.getJSONObject("domains").getJSONObject(domain).getLong("unplaced") == n) {
                    "Q16_NATIVE_UNPLACED_MISMATCH"
                }
            }
            return Capture(done.toString(), analysisStart, asOf, facts.toList(), unplaced.toMap())
        } finally {
            session.close()
        }
    }
}
