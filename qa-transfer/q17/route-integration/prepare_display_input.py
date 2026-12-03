#!/usr/bin/env python3
"""Stage one composed native display-input test after restoring the accepted read context."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parents[2]
root = repo / "qa-android"
subprocess.run([sys.executable, str(here / "prepare_read_context.py")], check=True)
main = root / "app/src/main/java/org/glukopapa/v3/m00"
names = ("GfV3Q17CatalogReader.kt", "GfV3Q17DraftDisplayInput.kt")
for name in names:
    assert not (main / name).exists()
    shutil.copyfile(here / name, main / name)
catalog = root / "app/src/main/assets/www/q04/nutrition.html"
assert hashlib.sha256(catalog.read_bytes()).hexdigest() == "72dfb13418e6af928c596960d050d916fec94628e4d9caad6981ee3dbd71c075"
test = root / "app/src/androidTest/java/org/glukopapa/v3/m00/Q17FactLinkInstrumentedTest.kt"
old = test.read_text()
method = "q17DraftDisplayInputUsesActualCatalogAndDoesNotInventFacts"
addition = """
    @Test fun q17DraftDisplayInputUsesActualCatalogAndDoesNotInventFacts() {
        val drafts = GfV3Q04NutritionDrafts(helper)
        val context = GfV3Q17ReadContext(storage,drafts)
        val input = GfV3Q17DraftDisplayInput(context,GfV3Q17CatalogReader(ctx.assets))
        val initial = context.readDraft()
        assertEquals(0,input.read().getJSONArray("baseCatalog").length())
        val plate = JSONArray()
            .put(JSONObject().put("kind","catalog").put("foodId","legacy:0001").put("amount",100))
            .put(JSONObject().put("kind","catalog").put("foodId","gf:00428").put("amount",120))
            .put(JSONObject().put("kind","manual").put("name","Synthetic manual totals")
                .put("carbs",0).put("protein",3).put("fat",4).put("kcal",48))
            .put(JSONObject().put("kind","catalog").put("foodId","___").put("amount",25))
            .put(JSONObject().put("kind","catalog").put("foodId","legacy:0001").put("amount",50))
        drafts.save(JSONObject().put("kind","plate").put("value",plate)
            .put("expectedRevision",initial.getLong("revision"))
            .put("expectedRestoreEpoch",initial.getString("restoreEpoch"))
            .put("expectedProfileToken",initial.getString("profileToken"))
            .put("idempotencyKey","qa17-display-input-01").toString())
        val revision=storage.revision()
        val result=input.read()
        assertEquals("GFStorage.Q17DraftDisplayInput.v1",result.getString("schema"))
        assertFalse(result.getBoolean("allowNumericAnalysis"))
        assertFalse(result.getBoolean("allowWrite"))
        val handoff=result.getJSONObject("draft")
        assertEquals("USER_DRAFT_UNVERIFIED",handoff.getString("trustStatus"))
        assertEquals(plate.toString(),handoff.getJSONArray("plate").toString())
        assertFalse(handoff.getJSONArray("plate").getJSONObject(2).has("amount"))
        val refs=result.getJSONArray("baseCatalog")
        assertEquals(2,refs.length())
        assertEquals("legacy:0001",refs.getJSONObject(0).getString("id"))
        assertEquals("Гречка варёная",refs.getJSONObject(0).getString("name"))
        assertEquals("г",refs.getJSONObject(0).getString("unit"))
        assertEquals("per_100g",refs.getJSONObject(0).getString("basis"))
        assertEquals("gf:00428",refs.getJSONObject(1).getString("id"))
        assertEquals("мл",refs.getJSONObject(1).getString("unit"))
        assertEquals("per_100ml",refs.getJSONObject(1).getString("basis"))
        assertEquals(revision,storage.revision())
        assertEquals(0,count("v3_events"))
        assertEquals(0,count("v3_meal_sessions"))
        drafts.save(JSONObject().put("kind","plate").put("value",JSONArray())
            .put("expectedRevision",handoff.getLong("revision"))
            .put("expectedRestoreEpoch",handoff.getString("restoreEpoch"))
            .put("expectedProfileToken",handoff.getString("profileToken"))
            .put("idempotencyKey","qa17-display-input-02").toString())
        val next=input.read()
        assertEquals(0,next.getJSONObject("draft").getJSONArray("plate").length())
        assertEquals(0,next.getJSONArray("baseCatalog").length())
        assertEquals(0,count("v3_events"))
        assertEquals(0,count("v3_meal_sessions"))
    }
"""
assert old.rstrip().endswith("}") and method not in old
test.write_text(old.rstrip()[:-1]+addition+"\n}\n")
runner = repo / "qa-transfer/q17/integration"
(runner / "tests.json").write_text(json.dumps({
    "org.glukopapa.v3.m00.Q17FactLinkInstrumentedTest": [method]
}))
print(json.dumps({"newScenario":method,"mainFiles":{name:hashlib.sha256((main/name).read_bytes()).hexdigest() for name in names},
    "uiAssetsAdded":0,"newWriterGrants":0,"scope":"native display input only"}))
