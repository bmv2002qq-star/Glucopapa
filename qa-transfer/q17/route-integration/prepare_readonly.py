from pathlib import Path
import json, re, shutil
here = Path(__file__).resolve().parent
repo = here.parents[2]
root = repo / "qa-android"
base = root / "app/src/androidTest/java/org/glukopapa/v3/m00"
source = base / "Q17QaReadOnlyConsumer.kt"
test = base / "Q17FactLinkInstrumentedTest.kt"
assert not source.exists()
old = test.read_text()
add = """
    @Test fun q17QaSummaryFreshReadAcrossLinkRevision() {
        recordFacts()
        val consumer = Q17QaReadOnlyConsumer(storage)
        val before = storage.readShellStamp()
        val empty = consumer.readSummary()
        assertEquals(0, empty.getInt("verifiedAssociationCount"))
        assertEquals("NOT_PROVEN", empty.getString("coverage"))
        assertEquals(before.getLong("revision"), storage.revision())
        assertEquals(0, count("v3_q17_fact_links"))
        confirm()
        val after = storage.readShellStamp()
        assertTrue(after.getLong("revision") > before.getLong("revision"))
        assertEquals(before.getLong("inputRevision"), after.getLong("inputRevision"))
        val summary = consumer.readSummary()
        assertEquals(1, summary.getInt("verifiedAssociationCount"))
        assertTrue(summary.getBoolean("pointInTimeOnly"))
        assertFalse(summary.getBoolean("allowWrite"))
        assertFalse(summary.getBoolean("allowNumericAnalysis"))
        assertEquals(after.getLong("revision"), storage.revision())
        assertEquals(1, count("v3_q17_fact_links"))
    }

    @Test fun q17QaSummaryCannotReuseRevokedReadGrant() {
        recordFacts()
        confirm()
        val consumer = Q17QaReadOnlyConsumer(storage)
        assertEquals(1, consumer.readSummary().getInt("verifiedAssociationCount"))
        grant("GFMealTimingService", "[]", "[]")
        val rev = storage.revision()
        assertTrue(runCatching { consumer.readSummary() }.isFailure)
        assertEquals(rev, storage.revision())
        assertEquals(1, count("v3_q17_fact_links"))
    }
"""
methods = re.findall(r"@Test\s+fun\s+(\w+)", add)
assert len(methods) == 2 and not any(m in old for m in methods)
assert old.rstrip().endswith("}")
shutil.copyfile(here / source.name, source)
test.write_text(old.rstrip()[:-1] + add + "\n}\n")
runner = repo / "qa-transfer/q17/integration"
(runner / "tests.json").write_text(json.dumps({"org.glukopapa.v3.m00.Q17FactLinkInstrumentedTest": methods}))
print(json.dumps({"testOnly": True, "newScenarios": methods, "mainSourceChanges": 0}))
