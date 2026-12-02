"""Require only the approved six cases, without failure, skip, or duplicate."""
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

TEST_CLASS = "org.glukopapa.v3.m00.Q17ReceiptReadbackInstrumentedTest"
EXPECTED = {
    "stableNativeKeyReturnsExistingReceiptWithoutNewFact",
    "changedPayloadUnderSameKeyFails",
    "revokedOwnerCannotReplayKnownKey",
    "receiptMatchesStoredFactInSameSnapshot",
    "backupBeforeFactRemovesEvidenceButDoesNotAuthorizeReplay",
    "backupAfterFactRetainsMatchingReceipt",
}
entries = []
for file in sorted(Path(sys.argv[1]).rglob("TEST-*.xml")):
    entries.extend(ET.parse(file).getroot().iter("testcase"))

assert len(entries) == len(EXPECTED), [entry.attrib for entry in entries]
assert {entry.get("name") for entry in entries} == EXPECTED
assert all(entry.get("classname") == TEST_CLASS for entry in entries)
assert not any(entry.find(tag) is not None for entry in entries for tag in ("failure", "error", "skipped"))
print(json.dumps({"class": TEST_CLASS, "passed": len(entries), "ids": sorted(EXPECTED)}, indent=2))
