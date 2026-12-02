#!/usr/bin/env python3
"""Apply Q16 v043 read-to-JS QA overlay to reconstructed v042 tree.
No overwrite, no database changes, no user-facing WebView route."""
from pathlib import Path
import sys
import hashlib
import json

if len(sys.argv) != 3:
    raise SystemExit("usage: apply_native_chain.py <v042 android-app> <v043 transfer root>")
root, transfer = map(Path, sys.argv[1:])
base = root / "app/src"
package = "java/org/glukopapa/v3/m00"
mapping = {
    "native/GfV3Q16ReadAdapter.kt": f"main/{package}/GfV3Q16ReadAdapter.kt",
    "native/GfV3Q16EvidenceInput.kt": f"main/{package}/GfV3Q16EvidenceInput.kt",
    "native/Q16JsChainHarness.kt": f"androidTest/{package}/Q16JsChainHarness.kt",
    "native/Q16ReadAdapterInstrumentedTest.kt": f"androidTest/{package}/Q16ReadAdapterInstrumentedTest.kt",
    **{name+".cjs": "androidTest/assets/q16/"+name+".cjs" for name in
       ("Q16Arithmetic","Q16Observations","Q16Module")}
}
assert (base / "main" / package / "GfV3Storage.kt").is_file(), "Missing reconstructed GFStorage"
assert (base / "androidTest" / package / "Q16CalculatedPublicationInstrumentedTest.kt").is_file(), "Missing v042 QA baseline"
prepared = []
for src, dest in mapping.items():
    target = base / dest
    if target.exists():
        raise SystemExit("Q16 overlay refuses overwrite: "+str(target))
    data = (transfer / src).read_bytes()
    if not data:
        raise SystemExit("Empty source: "+src)
    prepared.append((target, data, dest))
report = {}
for target, data, dest in prepared:
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as f:
        f.write(data)
    actual = target.read_bytes()
    assert actual == data, "Transfer mismatch"
    report[dest] = hashlib.sha256(actual).hexdigest()
print(json.dumps({"scope":"Q16_V043_QA_OVERLAY","files":report}, sort_keys=True))
