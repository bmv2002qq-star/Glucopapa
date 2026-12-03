#!/usr/bin/env python3
"""Compose existing accepted native draft and journal read contracts in one source overlay."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parents[2]
root = repo / "qa-android"
subprocess.run([sys.executable, str(here / "prepare_plate_handoff.py")], check=True)
main = root / "app/src/main/java/org/glukopapa/v3/m00/GfV3Q17ReadContext.kt"
assert not main.exists()
shutil.copyfile(here / main.name, main)
test = root / "app/src/androidTest/java/org/glukopapa/v3/m00/Q17FactLinkInstrumentedTest.kt"
old = test.read_text()
method = "q17NativeReadContextPreservesDraftAndAuthorizedJournal"
addition = """
    @Test fun q17NativeReadContextPreservesDraftAndAuthorizedJournal() {
        val drafts = GfV3Q04NutritionDrafts(helper)
        val context = GfV3Q17ReadContext(storage, drafts)
        val initial = context.readDraft()
        assertEquals(0, initial.getJSONArray("plate").length())
        val plate = JSONArray().put(JSONObject().put("kind","catalog")
            .put("foodId","gf:00042").put("amount",100.0))
        drafts.save(JSONObject().put("kind","plate").put("value",plate)
            .put("expectedRevision",initial.getLong("revision"))
            .put("idempotencyKey","qa17-native-context-draft")
            .put("expectedRestoreEpoch",initial.getString("restoreEpoch"))
            .put("expectedProfileToken",initial.getString("profileToken")).toString())
        recordFacts()
        val link = confirm()
        val rev = storage.revision()
        val current = context.readDraft()
        assertEquals(plate.toString(), current.getJSONArray("plate").toString())
        assertEquals("USER_DRAFT_UNVERIFIED",current.getString("trustStatus"))
        val journal = context.readJournalAssociations()
        assertEquals("NOT_PROVEN",journal.getString("coverage"))
        assertFalse(journal.getBoolean("allowNumericAnalysis"))
        assertFalse(journal.getBoolean("allowWrite"))
        assertEquals(1,journal.getJSONArray("associations").length())
        assertEquals(link.id,journal.getJSONArray("associations").getJSONObject(0).getString("linkId"))
        assertEquals(2,count("v3_events"))
        assertEquals(1,count("v3_meal_sessions"))
        assertEquals(1,count("v3_q17_fact_links"))
        assertEquals(rev,storage.revision())
        grant("GFMealTimingService","[]","[]")
        assertTrue(runCatching { context.readJournalAssociations() }.isFailure)
        assertEquals(plate.toString(),context.readDraft().getJSONArray("plate").toString())
        assertEquals(2,count("v3_events"))
        assertEquals(1,count("v3_q17_fact_links"))
    }
"""
assert old.rstrip().endswith("}") and method not in old
test.write_text(old.rstrip()[:-1] + addition + "\n}\n")
runner = repo / "qa-transfer/q17/integration"
(runner / "tests.json").write_text(json.dumps({
    "org.glukopapa.v3.m00.Q17FactLinkInstrumentedTest": [method]
}))
print(json.dumps({"nativeContextSha256": hashlib.sha256(main.read_bytes()).hexdigest(),
    "newScenario":method,"uiAssetsAdded":0,"newWriterGrants":0}))
