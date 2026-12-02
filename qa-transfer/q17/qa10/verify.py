"""Verify every expected native case ran exactly once, without failure or skip."""
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

cases = json.loads(Path(__file__).with_name("tests.json").read_text())
expected = {(owner, test) for owner, methods in cases.items() for test in methods}
results = {}
for source in sorted(Path(sys.argv[1]).rglob("TEST-*.xml")):
    for result in ET.parse(source).getroot().iter("testcase"):
        key = (result.get("classname"), result.get("name"))
        assert key not in results, ("duplicate result", key)
        assert not any(result.find(tag) is not None for tag in ("failure", "error", "skipped")), key
        results[key] = result
assert set(results) == expected, {"missing": sorted(expected - results.keys()),
                                  "unexpected": sorted(results.keys() - expected)}
print(json.dumps({"passed": len(results), "classes": cases}, indent=2))
