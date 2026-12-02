"""Verify exact source and Android test inventory for the isolated combined candidate."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

here = Path(__file__).resolve().parent
api, action = sys.argv[1:]
tests = json.loads((here / "tests.json").read_text())["31" if api == "31" else "matrix"]
expected = {(owner, test) for owner, methods in tests.items() for test in methods}
if action == "prepare":
    manifest = json.loads((here / "source.json").read_text())
    with ZipFile(here / "candidate.zip") as archive:
        assert len(archive.namelist()) == len(manifest) == 270
        assert set(archive.namelist()) == set(manifest)
        for name, digest in manifest.items():
            assert not Path(name).is_absolute() and ".." not in Path(name).parts
            assert sha256(archive.read(name)).hexdigest() == digest, name
        target = Path("qa-android")
        target.mkdir()
        archive.extractall(target)
    print(",".join(f"{owner}#{test}" for owner, test in sorted(expected)))
elif action == "verify":
    results = {}
    for path in Path("qa-android/app/build/outputs/androidTest-results").rglob("TEST-*.xml"):
        for case in ElementTree.parse(path).iter("testcase"):
            key = case.get("classname"), case.get("name")
            assert key not in results, key
            results[key] = [node.tag for node in case if node.tag in ("failure", "error", "skipped")]
    bad = {str(k): v for k, v in results.items() if v}
    print(json.dumps({"api": api, "expected": len(expected), "observed": len(results),
                      "missing": sorted(expected - results.keys()),
                      "unexpected": sorted(results.keys() - expected), "bad": bad}, indent=2))
    assert results.keys() == expected and not bad
else:
    raise SystemExit("Unknown action")
