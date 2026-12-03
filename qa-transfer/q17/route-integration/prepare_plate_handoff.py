#!/usr/bin/env python3
"""Stage native Q04 -> Q17 draft handoff on the verified ordinary QA source."""
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parents[2]
root = repo / "qa-android"
main = root / "app/src/main/java/org/glukopapa/v3/m00/GfV3Q04NutritionDrafts.kt"
test = root / "app/src/androidTest/java/org/glukopapa/v3/m00/Q04NativeDraftsInstrumentedTest.kt"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(main) == "0fed9114e9e0a2006f643d51326c0bc8c2d73d548cf9460077448a5298617989"
assert sha(test) == "ce5b8a2fba4673624718077bc2f567cb3411851ad4f336d6428260ad81d826d5"
native = """
    /** Native Q17 handoff: exact saved Q04 draft, not a meal fact or a calculation input.
     * Retains catalog identifiers and manual totals without inventing mass or nutrients.
     * Read-only: no independent store, no JS writer, no grant change.
     */
    internal fun readPlateForQ17(): JSONObject {
        val snapshot = read()
        check(snapshot.getBoolean("profileConfigured")) { "Q17_DRAFT_PROFILE_REQUIRED" }
        check(snapshot.getString("source") == "GFStorage_NATIVE" &&
            snapshot.getString("trustStatus") == "USER_DRAFT_UNVERIFIED")
        val state = snapshot.getJSONObject("state")
        val plate = state.getJSONArray("plate")
        val prefs = state.getJSONObject("foodPrefs")
        validate("plate", plate)
        validate("foodPrefs", prefs)
        val ids = mutableSetOf<String>()
        for (i in 0 until plate.length()) {
            val item = plate.getJSONObject(i)
            if (item.getString("kind") == "catalog") ids.add(item.getString("foodId"))
        }
        val referenced = JSONArray()
        val custom = prefs.getJSONArray("custom")
        for (i in 0 until custom.length()) {
            val entry = custom.getJSONObject(i)
            if (entry.getString("id") in ids) referenced.put(entry)
        }
        return JSONObject().put("schema", "GFStorage.Q17DraftHandoff.v1")
            .put("source", "GFStorage_NATIVE").put("trustStatus", "USER_DRAFT_UNVERIFIED")
            .put("revision", snapshot.getLong("revision"))
            .put("restoreEpoch", snapshot.getString("restoreEpoch"))
            .put("profileToken", snapshot.getString("profileToken"))
            .put("plate", plate).put("referencedCustomFoods", referenced)
    }

    /** Point-in-time recheck for display. Not an authorization to write or calculate. */
    internal fun requireCurrentPlateForQ17(previous: JSONObject): JSONObject {
        check(previous.getString("schema") == "GFStorage.Q17DraftHandoff.v1") {
            "Q17_DRAFT_SCHEMA_INVALID"
        }
        val current = readPlateForQ17()
        check(current.getLong("revision") == previous.getLong("revision") &&
            current.getString("restoreEpoch") == previous.getString("restoreEpoch") &&
            current.getString("profileToken") == previous.getString("profileToken") &&
            current.getJSONArray("plate").toString() == previous.getJSONArray("plate").toString() &&
            current.getJSONArray("referencedCustomFoods").toString() ==
                previous.getJSONArray("referencedCustomFoods").toString()) { "Q17_DRAFT_CONTEXT_CHANGED" }
        return current
    }

"""
source = main.read_text()
anchor = "    private fun onlyKeys("
assert source.count(anchor) == 1
main.write_text(source.replace(anchor, native + anchor))
method = "q17NativeDraftHandoffPreservesSourceAndRejectsStaleContext"
addition = """
    @Test fun q17NativeDraftHandoffPreservesSourceAndRejectsStaleContext() {
        val mixed = plate().put(JSONObject().put("kind","manual")
            .put("name","Synthetic manual entry").put("carbs",12.0)
            .put("protein",3.0).put("fat",4.0).put("kcal",96.0))
        drafts.save(command("plate",mixed,currentRevision(),"q17-handoff-01"))
        val revision = currentRevision()
        val first = drafts.readPlateForQ17()
        assertEquals("USER_DRAFT_UNVERIFIED",first.getString("trustStatus"))
        assertEquals(mixed.toString(),first.getJSONArray("plate").toString())
        assertEquals(0,first.getJSONArray("referencedCustomFoods").length())
        assertEquals(revision,first.getLong("revision"))
        assertEquals(first.toString(),drafts.requireCurrentPlateForQ17(first).toString())
        assertFalse(first.getJSONArray("plate").getJSONObject(1).has("amount"))
        assertEquals(revision,currentRevision())
        assertEquals(0L,count("v3_meal_sessions"))
        assertEquals(0L,count("v3_events"))
        drafts.save(command("plate",JSONArray(),revision,"q17-handoff-02"))
        val updated = currentRevision()
        assertTrue(runCatching { drafts.requireCurrentPlateForQ17(first) }.isFailure)
        assertEquals(0,drafts.readPlateForQ17().getJSONArray("plate").length())
        assertEquals(updated,currentRevision())
        assertEquals(0L,count("v3_meal_sessions"))
        assertEquals(0L,count("v3_events"))
    }
"""
old = test.read_text()
assert old.rstrip().endswith("}") and method not in old
test.write_text(old.rstrip()[:-1] + addition + "\n}\n")
runner = repo / "qa-transfer/q17/integration"
(runner / "tests.json").write_text(json.dumps({
    "org.glukopapa.v3.m00.Q04NativeDraftsInstrumentedTest": [method]
}))
print(json.dumps({"mainFilesChanged":1,"testFilesChanged":1,"newScenario":method,
    "mainSha256":sha(main),"testSha256":sha(test)}))
