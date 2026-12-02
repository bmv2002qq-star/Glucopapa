package org.glukopapa.v3.m00

import org.json.JSONArray
import org.json.JSONObject
import java.time.Instant

/**
 * Normalize the evidence actually released by the native Q16 history port.
 * This is not a new persistence layer. Receipt-bound injections are facts, not
 * automatically meal/correction doses. Canonical meal proof is not a bolus link.
 */
internal object GfV3Q16EvidenceInput {
    internal fun normalize(capture: GfV3Q16ReadAdapter.Capture): JSONObject {
        val done = JSONObject(capture.completionJson)
        val revision = done.getLong("inputRevision")
        val facts = JSONArray()
        val rapid = JSONArray()
        val meals = JSONArray()
        val rejected = JSONArray()
        val seen = mutableSetOf<Pair<String,String>>()
        for (staged in capture.facts) {
            val row = JSONObject(staged.rawRowJson)
            val proof = JSONObject(staged.rawProofJson)
            val id = row.getString("historyRecordId")
            check(id.isNotBlank() && id == proof.getString("recordId") &&
                GfV3Q16EvidenceBinding.digest(staged.rawRowJson) == proof.getString("rowSha256")) {
                "Q16_NORMALIZATION_ROW_BINDING"
            }
            val status = proof.getString("status")
            val time = Instant.ofEpochSecond(row.getLong("historyEpochSecond"), row.getLong("historyNano"))
            // mealHistory can contain multiple revisions of one session, so do
            // not impose an event identity rule on that contextual domain.
            if (staged.domain in setOf("events", "mealSessions", "cgm")) {
                check(seen.add(staged.domain to id)) { "Q16_NORMALIZATION_DUPLICATE_FACT" }
            }
            val entry = JSONObject().put("domain",staged.domain).put("id",id)
                .put("atUtc",time.toString()).put("status",status)
                .put("rowSha256",proof.getString("rowSha256"))
                .put("pageIndex",staged.pageIndex)
            facts.put(entry)
            when (staged.domain) {
                "events" -> if (row.opt("event_type") == "insulin_injection") {
                    if (status == "RAPID_RECEIPT_BOUND") {
                        val p = JSONObject(row.getString("payload_json"))
                        val units = (p.opt("units") as? Number)?.toDouble()
                        check(p.opt("eventId") == id && p.opt("insulinId") == "rinfast" &&
                            p.opt("insulinClass") == "rapid" && units != null &&
                            units.isFinite() && units > 0.0) { "Q16_NORMALIZATION_RAPID_PAYLOAD" }
                        rapid.put(JSONObject(entry.toString()).put("units",units)
                            .put("purpose","UNKNOWN").put("mealAssociation","UNKNOWN"))
                    } else {
                        rejected.put(JSONObject(entry.toString()).put("reason","INSULIN_RECEIPT_NOT_VERIFIED"))
                    }
                }
                "mealSessions" -> if (status == "MEAL_FACT_BOUND") {
                    val canonical = proof.getJSONObject("canonicalMeal")
                    val raw = row.getString("payload_json")
                    val available = Instant.parse(canonical.getString("availableAtUtc"))
                    check(canonical.getString("scope") == "Q14_PRODUCER_PAYLOAD_ONLY" &&
                        canonical.getString("sessionId") == id &&
                        canonical.getLong("revision") <= revision &&
                        Instant.parse(canonical.getString("occurredAtUtc")) == time &&
                        available >= time && available <= capture.asOf &&
                        GfV3Q16EvidenceBinding.digest(raw) == canonical.getString("factDigest")) {
                        "Q16_NORMALIZATION_CANONICAL_MEAL"
                    }
                    meals.put(JSONObject(entry.toString())
                        .put("eventId",canonical.getString("eventId"))
                        .put("availableAtUtc",available.toString())
                        .put("factDigest",canonical.getString("factDigest"))
                        .put("producerPayloadJson",raw)
                        .put("injectionAssociation","UNKNOWN"))
                } else {
                    rejected.put(JSONObject(entry.toString()).put("reason","MEAL_FACT_NOT_BOUND"))
                }
            }
        }
        return JSONObject().put("version","0.1.0").put("scope","NATIVE_RECORDED_EVIDENCE_ONLY")
            .put("profileId",done.getString("profileId")).put("sessionId",done.getString("sessionId"))
            .put("revision",done.getLong("revision")).put("inputRevision",revision)
            .put("epoch",done.getLong("restoreEpoch")).put("permissionGeneration",done.getLong("q16PermissionGeneration"))
            .put("timeZone",done.getString("timeZone")).put("fromIso",capture.analysisStart.toString())
            .put("asOfIso",capture.asOf.toString()).put("facts",facts)
            .put("verifiedRapidFacts",rapid).put("canonicalMealFacts",meals).put("excluded",rejected)
            .put("unplacedByDomain",JSONObject(capture.unplacedByDomain))
            // The current port has no verified meal-bolus pair/pure correction
            // selection contract. Do not synthesize one using proximity.
            .put("meals",JSONArray()).put("corrections",JSONArray())
            .put("pairStatus","NOT_PROVEN").put("dailyCoverage","NOT_PROVEN")
            .put("allowDose",false).put("autoApply",false)
    }
}
